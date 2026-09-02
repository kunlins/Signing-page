from __future__ import annotations

import io
import re
import zipfile
from collections import OrderedDict
from datetime import datetime

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from longboard_rules import (
    SCOPE_LABELS,
    LongBoardItem,
    expanded_items,
    party_display,
    subject_label,
)
from longboard_schemas import LongBoardDocument, LongBoardProject, LongBoardSubject


BURGUNDY = "8C2D34"
DARK_BLUE = "213E6A"
LIGHT_BLUE = "DCE6F1"
LIGHT_GREEN = "EAF1DD"
LIGHT_PEACH = "FDE9D9"
LIGHT_GRAY = "ECECEC"
CN_FONT = "Songti SC"
EN_FONT = "Times New Roman"

PARTY_FILLS = {
    "issuer_counsel": LIGHT_BLUE,
    "sponsor_counsel": LIGHT_GREEN,
    "auditor": LIGHT_GRAY,
    "overseas_counsel": "FFF2CC",
    "share_registrar": LIGHT_PEACH,
    "receiving_bank": "E2F0D9",
    "company": "FFFFFF",
    "other": "FFFFFF",
}


def safe_filename(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", "_", value).strip().rstrip(".")
    return value[:150] or "document"


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def _set_cell_margins(cell, top=70, start=80, bottom=70, end=80) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def _set_font(run, font: str = EN_FONT, size: float = 11, bold: bool = False, color: str | None = None) -> None:
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    r_fonts.set(qn("w:ascii"), font)
    r_fonts.set(qn("w:hAnsi"), font)
    r_fonts.set(qn("w:eastAsia"), CN_FONT)
    r_fonts.set(qn("w:cs"), font)


def _paragraph(doc: Document, text: str = "", *, align=WD_ALIGN_PARAGRAPH.LEFT, bold=False, size=11, font=EN_FONT, after=5):
    paragraph = doc.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    _set_font(run, font=font, size=size, bold=bold)
    return paragraph


def _rich_paragraph(doc: Document, parts: list[tuple[str, bool]], *, align=WD_ALIGN_PARAGRAPH.LEFT, size=11, font=EN_FONT, after=5):
    paragraph = doc.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.0
    for text, bold in parts:
        if text:
            run = paragraph.add_run(text)
            _set_font(run, font=font, size=size, bold=bold)
    return paragraph


def _page_break(doc: Document) -> None:
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def _signature_line(doc: Document, after=6) -> None:
    _paragraph(doc, "_" * 38, after=after)


def _new_doc() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    doc.styles["Normal"].font.name = EN_FONT
    doc.styles["Normal"].font.size = Pt(11)
    doc.styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
    properties = doc.core_properties
    properties.author = ""
    properties.last_modified_by = ""
    properties.comments = ""
    properties.title = ""
    properties.subject = ""
    return doc


def _usage_footer(doc: Document, purpose: str) -> None:
    label = (purpose or "签署文件").strip()
    for section in doc.sections:
        section.footer_distance = Cm(0.8)
        paragraph = section.footer.paragraphs[0]
        paragraph.text = ""
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(f"〔签字页（{label}）〕")
        _set_font(run, font=CN_FONT, size=9)


def _name_parts(subject: LongBoardSubject) -> list[tuple[str, bool]]:
    parts: list[tuple[str, bool]] = []
    if subject.name_en:
        parts.append((subject.name_en, True))
    if subject.name_cn:
        if parts:
            parts.append(("（", False))
        parts.append((subject.name_cn, True))
        if subject.name_en:
            parts.append(("）", False))
    return parts


def _signer_parts(subject: LongBoardSubject) -> list[tuple[str, bool]]:
    name_en = subject.signer_name_en or (subject.name_en if subject.subject_type == "individual" else "")
    name_cn = subject.signer_name_cn or (subject.name_cn if subject.subject_type == "individual" else "")
    parts: list[tuple[str, bool]] = []
    if name_en:
        parts.append((name_en, True))
    if name_cn:
        if parts:
            parts.append(("（", False))
        parts.append((name_cn, True))
        if name_en:
            parts.append(("）", False))
    return parts


def _title_parts(subject: LongBoardSubject) -> list[tuple[str, bool]]:
    parts: list[tuple[str, bool]] = []
    if subject.title_en:
        parts.append((subject.title_en, True))
    if subject.title_cn:
        if parts:
            parts.append((" / ", False))
        parts.append((subject.title_cn, True))
    return parts


def _subject_name_lines(doc: Document, subject: LongBoardSubject, after=5) -> None:
    if subject.name_en:
        _paragraph(doc, subject.name_en, bold=True, after=after)
    if subject.name_cn:
        _paragraph(doc, subject.name_cn, bold=True, font=CN_FONT, after=after)


def _signer_lines(doc: Document, subject: LongBoardSubject) -> None:
    name_en = subject.signer_name_en or (subject.name_en if subject.subject_type == "individual" else "")
    name_cn = subject.signer_name_cn or (subject.name_cn if subject.subject_type == "individual" else "")
    if name_en:
        _rich_paragraph(doc, [("Name: ", False), (name_en, True)])
    if name_cn:
        _rich_paragraph(doc, [("姓名：", False), (name_cn, True)], font=CN_FONT)


def _title_lines(doc: Document, subject: LongBoardSubject) -> None:
    if subject.title_en:
        _rich_paragraph(doc, [("Title: ", False), (subject.title_en, True)])
    if subject.title_cn:
        _rich_paragraph(doc, [("职位：", False), (subject.title_cn, True)], font=CN_FONT)


def _corporate_block(doc: Document, subject: LongBoardSubject, heading: str = "For and on behalf of") -> None:
    _paragraph(doc, heading)
    _subject_name_lines(doc, subject, after=5)
    _paragraph(doc, "", after=7)
    _signature_line(doc)
    _signer_lines(doc, subject)
    _title_lines(doc, subject)


def _individual_block(doc: Document, subject: LongBoardSubject, *, witness: bool = False) -> None:
    if witness:
        _paragraph(doc, "Signed by")
        _subject_name_lines(doc, subject, after=5)
    _signature_line(doc)
    _signer_lines(doc, subject)
    _title_lines(doc, subject)
    if witness:
        _paragraph(doc, "in the presence of:", after=12)
        _signature_line(doc)
        _paragraph(doc, "Witness name:")


def _corporate_general_page(doc: Document, subject: LongBoardSubject) -> None:
    if subject.subject_type == "corporate":
        _corporate_block(doc, subject)
    else:
        _individual_block(doc, subject)


def _corporate_hkua_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "IN WITNESS WHEREOF this signature page has been executed on the date stated in the agreement.", after=14)
    if subject.subject_type == "corporate":
        _paragraph(doc, "Signed for and on behalf of")
        _subject_name_lines(doc, subject, after=5)
        _paragraph(doc, "", after=5)
        _signature_line(doc)
        _signer_lines(doc, subject)
        _title_lines(doc, subject)
    else:
        _individual_block(doc, subject)
    _paragraph(doc, "in the presence of:", after=10)
    _signature_line(doc)
    _paragraph(doc, "Witness name:")


def _corporate_iua_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "Very truly yours,", after=12)
    _corporate_general_page(doc, subject)


def _profit_board_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "Approved on behalf of the Board of Directors of")
    _subject_name_lines(doc, subject, after=7)
    _signature_line(doc)
    _signer_lines(doc, subject)
    _title_lines(doc, subject)


def _pricing_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "CONFIRMED AND ACCEPTED", bold=True, after=4)
    _paragraph(doc, "As of __________________________", after=14)
    _corporate_general_page(doc, subject)


def _specimen_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "SCHEDULE 1: SPECIMEN SIGNATURES", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12, after=14)
    _rich_paragraph(doc, _name_parts(subject), align=WD_ALIGN_PARAGRAPH.CENTER, after=14)
    table = doc.add_table(rows=2, cols=3)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, text in enumerate(["Name", "Title", "Specimen signature"]):
        table.cell(0, index).text = text
    signer = " ".join(text for text, _ in _signer_parts(subject))
    title = " ".join(text for text, _ in _title_parts(subject))
    table.cell(1, 0).text = signer
    table.cell(1, 1).text = title
    table.cell(1, 2).text = ""
    for row_index, row in enumerate(table.rows):
        for cell in row.cells:
            _set_cell_margins(cell, top=120, bottom=120)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    _set_font(run, font=CN_FONT, bold=True)


def _certificate_page(doc: Document, subject: LongBoardSubject) -> None:
    _paragraph(doc, "IN WITNESS whereof the undersigned has executed this certificate.", after=14)
    _paragraph(doc, "Dated: __________________________", after=14)
    _signature_line(doc)
    _signer_lines(doc, subject)
    _title_lines(doc, subject)


def _add_one_page(doc: Document, subject: LongBoardSubject, family: str) -> None:
    if family == "corporate_hkua":
        _corporate_hkua_page(doc, subject)
    elif family == "corporate_iua":
        _corporate_iua_page(doc, subject)
    elif family == "profit_board":
        _profit_board_page(doc, subject)
    elif family == "pricing_acceptance":
        _pricing_page(doc, subject)
    elif family == "specimen_signatures":
        _specimen_page(doc, subject)
    elif family == "individual_witness":
        _individual_block(doc, subject, witness=True)
    elif family == "certificate":
        _certificate_page(doc, subject)
    elif family == "individual_signature":
        _individual_block(doc, subject)
    else:
        _corporate_general_page(doc, subject)


def build_signing_document(document: LongBoardDocument, subject: LongBoardSubject) -> Document | None:
    if not document.enabled or not document.generate_document or document.template_family == "none":
        return None
    doc = _new_doc()
    for copy_index in range(document.copies):
        if copy_index:
            _page_break(doc)
        _add_one_page(doc, subject, document.template_family)
    _usage_footer(doc, document.name_cn or document.name_en or document.purpose)
    return doc


def _style_table_cell(cell, *, bold=False, color=None, align=WD_ALIGN_PARAGRAPH.LEFT, size=8.5) -> None:
    _set_cell_margins(cell)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.alignment = align
        paragraph.paragraph_format.space_after = Pt(0)
        for run in paragraph.runs:
            _set_font(run, font=CN_FONT, size=size, bold=bold, color=color)


def _repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    tr_pr.append(marker)


def _keep_table_row_together(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:cantSplit")
    marker.set(qn("w:val"), "true")
    tr_pr.append(marker)


def _checklist_document_subjects(project: LongBoardProject, document: LongBoardDocument) -> list[LongBoardSubject]:
    return [item.subject for item in expanded_items(project) if item.document.id == document.id]


def build_checklist(project: LongBoardProject) -> Document:
    doc = _new_doc()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.left_margin = Cm(1.27)
    section.right_margin = Cm(1.27)
    section.top_margin = Cm(1.27)
    section.bottom_margin = Cm(1.27)

    _paragraph(doc, project.project_name, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14)
    _paragraph(doc, "长董事会签署文件清单", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=13, font=CN_FONT)
    _paragraph(doc, "Long Board Signature Page Checklist", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11, after=10)

    table = doc.add_table(rows=1, cols=7)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [Cm(1.2), Cm(6.0), Cm(3.4), Cm(1.6), Cm(4.2), Cm(3.2), Cm(4.3)]
    headers = ["序号", "文件名", "适用主体／签署人", "份数", "文件用途", "负责方", "备注"]
    for index, (cell, text) in enumerate(zip(table.rows[0].cells, headers)):
        cell.text = text
        cell.width = widths[index]
        _set_cell_shading(cell, DARK_BLUE)
        _style_table_cell(cell, bold=True, color="FFFFFF", align=WD_ALIGN_PARAGRAPH.CENTER, size=9)
    for column, width in zip(table.columns, widths):
        column.width = width
    _repeat_table_header(table.rows[0])
    _keep_table_row_together(table.rows[0])

    last_section = None
    enabled_documents = [document for document in project.documents if document.enabled]
    for index, document in enumerate(enabled_documents, start=1):
        if document.section != last_section:
            cells = table.add_row().cells
            merged = cells[0].merge(cells[-1])
            merged.text = document.section
            _set_cell_shading(merged, BURGUNDY)
            _style_table_cell(merged, bold=True, color="FFFFFF", size=9)
            _keep_table_row_together(table.rows[-1])
            last_section = document.section

        subjects = _checklist_document_subjects(project, document)
        subject_names = "\n".join(subject_label(subject) for subject in subjects) or f"（未录入{SCOPE_LABELS.get(document.scope, document.scope)}）"
        row = table.add_row().cells
        reference = document.number.strip() or str(index)
        row[0].text = reference
        row[1].text = "\n".join(value for value in [document.name_cn, document.name_en] if value)
        row[2].text = subject_names
        row[3].text = str(document.copies)
        row[4].text = document.purpose or document.name_cn or document.name_en
        row[5].text = party_display(project, document.responsible_party)
        generation_note = "" if document.generate_document else "仅列入 Checklist，不生成 Word。"
        row[6].text = " ".join(value for value in [document.note, generation_note] if value)
        _set_cell_shading(row[5], PARTY_FILLS.get(document.responsible_party, "FFFFFF"))
        for cell_index, cell in enumerate(row):
            cell.width = widths[cell_index]
            _style_table_cell(
                cell,
                bold=cell_index == 2,
                align=WD_ALIGN_PARAGRAPH.CENTER if cell_index in {0, 3, 5} else WD_ALIGN_PARAGRAPH.LEFT,
            )
        _keep_table_row_together(table.rows[-1])
    return doc


def doc_to_bytes(doc: Document) -> bytes:
    payload = io.BytesIO()
    doc.save(payload)
    return payload.getvalue()


def checklist_filename(project: LongBoardProject, generated_at: datetime | None = None) -> str:
    stamp = (generated_at or datetime.now()).strftime("%Y%m%d")
    return safe_filename(f"{project.project_name} - Long Board Signature Page Checklist ({stamp})") + ".docx"


def pack_root_name(project: LongBoardProject, party: str, generated_at: datetime | None = None) -> str:
    generated_at = generated_at or datetime.now()
    if party == "all":
        return safe_filename(f"{project.project_name} - Long Board signing pages - {generated_at.strftime('%m%d')}")
    return safe_filename(
        f"{project.project_name} - Long Board signing pages - {party_display(project, party)} {generated_at.strftime('%m%d')}"
    )


def pack_filename(project: LongBoardProject, party: str, generated_at: datetime | None = None) -> str:
    return pack_root_name(project, party, generated_at) + ".zip"


def _alpha(index: int) -> str:
    output = ""
    value = index
    while True:
        output = chr(ord("A") + value % 26) + output
        value = value // 26 - 1
        if value < 0:
            return output


def _subject_folder(subject: LongBoardSubject, index_map: dict[str, int]) -> str:
    roles = set(subject.roles)
    if "issuer" in roles:
        return "A. 公司"
    if "controlling_shareholder" in roles:
        section = "C. 控股股东"
    else:
        section = "B. 董事、高管及公司秘书"
    return f"{section}/{_alpha(index_map[subject.id])}. {safe_filename(subject_label(subject))}"


def _item_filename(project: LongBoardProject, item: LongBoardItem) -> str:
    document, subject = item.document, item.subject
    label = document.name_en or document.name_cn or "Signing page"
    name = subject_label(subject)
    stem = f"{item.reference}. {project.project_name} - {label} - {name} ({document.copies}份)"
    return safe_filename(stem) + ".docx"


def generate_pack(project: LongBoardProject, party: str = "all") -> bytes:
    generated_at = datetime.now()
    root = pack_root_name(project, party, generated_at)
    output = io.BytesIO()
    filtered_items = [
        item for item in expanded_items(project)
        if item.document.generate_document
        and item.document.template_family != "none"
        and (party == "all" or item.document.responsible_party == party)
    ]
    non_issuer_subjects = []
    for item in filtered_items:
        if "issuer" not in item.subject.roles and item.subject.id not in non_issuer_subjects:
            non_issuer_subjects.append(item.subject.id)
    index_map = {subject_id: index for index, subject_id in enumerate(non_issuer_subjects)}

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{root}/{checklist_filename(project, generated_at)}", doc_to_bytes(build_checklist(project)))
        for item in filtered_items:
            document = build_signing_document(item.document, item.subject)
            if not document:
                continue
            folder = _subject_folder(item.subject, index_map)
            archive.writestr(
                f"{root}/{folder}/{_item_filename(project, item)}",
                doc_to_bytes(document),
            )
    return output.getvalue()
