import io
import zipfile

from docx import Document
from docx.oxml.ns import qn

from longboard_docgen import build_checklist, build_signing_document, generate_pack
from longboard_rules import default_documents, expanded_items, preview_rows
from longboard_schemas import LongBoardIntermediaries, LongBoardProject, LongBoardSubject


def sample_long_board_project():
    documents = default_documents()
    return LongBoardProject(
        project_name="Project Long Board",
        intermediaries=LongBoardIntermediaries(
            issuer_counsel="Issuer Counsel LLP",
            issuer_counsel_abbreviation="IC",
            sponsor_counsel="Jingtian & Gongcheng LLP",
            sponsor_counsel_abbreviation="JTHK",
            auditor="EY",
            overseas_counsel="Davis Polk",
            share_registrar="Computershare",
        ),
        subjects=[
            LongBoardSubject(
                id="issuer",
                subject_type="corporate",
                name_en="Long Board Issuer Limited",
                name_cn="长董事会发行人有限公司",
                signer_name_en="Alex Chan",
                signer_name_cn="陈安",
                title_en="Executive Director and Chief Executive Officer",
                title_cn="执行董事兼首席执行官",
                roles=["issuer"],
            ),
            LongBoardSubject(
                id="director",
                name_en="Alex Chan",
                name_cn="陈安",
                salutation="Mr.",
                title_en="Executive Director and Chief Executive Officer",
                title_cn="执行董事兼首席执行官",
                roles=["executive_director", "chief_executive_officer"],
            ),
            LongBoardSubject(
                id="cfo",
                name_en="Betty Lee",
                name_cn="李明",
                title_en="Chief Financial Officer",
                title_cn="首席财务官",
                roles=["chief_financial_officer", "senior_management"],
            ),
            LongBoardSubject(
                id="shareholder",
                subject_type="corporate",
                name_en="Controlling Shareholder Limited",
                name_cn="控股股东有限公司",
                signer_name_en="Chris Wong",
                signer_name_cn="王强",
                title_en="Director",
                title_cn="董事",
                roles=["controlling_shareholder"],
            ),
        ],
        documents=documents,
    )


def document_text(doc):
    values = [paragraph.text for paragraph in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            values.extend(cell.text for cell in row.cells)
    return "\n".join(values)


def test_combined_catalogue_contains_all_responsible_parties():
    documents = {document.id: document for document in default_documents()}
    assert documents["hkua_company"].responsible_party == "sponsor_counsel"
    assert documents["ed_responsibility"].responsible_party == "issuer_counsel"
    assert documents["accountants_report_lor"].responsible_party == "auditor"
    assert documents["share_registrar_agreement"].responsible_party == "share_registrar"
    assert documents["hkua_company"].copies == 14
    assert documents["ed_verification"].copies == 8


def test_multi_role_person_gets_each_applicable_document_once():
    project = sample_long_board_project()
    rows = preview_rows(project)
    director_verification = [
        row for row in rows
        if row["document_id"] == "ed_verification" and row["subject_id"] == "director"
    ]
    ceo_certificate = [
        row for row in rows
        if row["document_id"] == "ceo_certificate" and row["subject_id"] == "director"
    ]
    assert len(director_verification) == 1
    assert len(ceo_certificate) == 1


def test_checklist_has_explicit_party_column_and_subjects():
    project = sample_long_board_project()
    doc = build_checklist(project)
    text = document_text(doc)
    assert "负责方" in text
    assert "JTHK" in text
    assert "IC" in text
    assert "EY" in text
    assert "Long Board Issuer Limited" in text
    assert "Alex Chan" in text
    section = doc.sections[0]
    assert round(section.page_width.cm, 1) == 29.7
    assert round(section.page_height.cm, 1) == 21.0
    assert doc.tables[0].rows[0]._tr.get_or_add_trPr().find(qn("w:tblHeader")) is not None


def test_signature_document_uses_footer_and_bold_named_values():
    project = sample_long_board_project()
    item = next(item for item in expanded_items(project) if item.document.id == "verification_company")
    item.document.copies = 2
    doc = build_signing_document(item.document, item.subject)
    assert doc is not None
    assert "签字页" not in document_text(doc)
    assert doc.sections[0].footer.paragraphs[0].text == "〔签字页（验证笔记签字页）〕"
    assert round(doc.sections[0].page_width.cm, 1) == 21.0
    assert round(doc.sections[0].page_height.cm, 1) == 29.7
    assert sum(1 for paragraph in doc.paragraphs for run in paragraph.runs if run.text == item.subject.name_en and run.bold is True) == 2
    page_breaks = doc._element.xpath(".//w:br[@w:type='page']")
    assert len(page_breaks) == 1


def test_pack_uses_checklist_numbers_subject_names_and_no_manifest():
    project = sample_long_board_project()
    payload = generate_pack(project, party="all")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = archive.namelist()
        assert not any(name.endswith("Generation Manifest.txt") for name in names)
        assert any("/A. 公司/2. Project Long Board - Verification notes signature pages - Long Board Issuer Limited 长董事会发行人有限公司 (8份).docx" in name for name in names)
        assert any("/B. 董事、高管及公司秘书/A. Alex Chan 陈安/2. Project Long Board - Verification notes signature pages - Alex Chan 陈安 (8份).docx" in name for name in names)
        signing_name = next(name for name in names if name.endswith("Verification notes signature pages - Long Board Issuer Limited 长董事会发行人有限公司 (8份).docx"))
        generated = Document(io.BytesIO(archive.read(signing_name)))
        assert generated.sections[0].footer.paragraphs[0].text == "〔签字页（验证笔记签字页）〕"
