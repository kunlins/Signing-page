import io
import zipfile

from schemas import Capacity, Counsel, Entity, Person, ProjectData
from docgen import (
    _person_titles,
    build_checklist,
    build_signing_document,
    generate_pack,
)
from rules import checklist_items


def sample_project():
    person = Person(
        id="p1",
        name_en="Zhang Yu",
        name_cn="张宇",
        salutation="Mr.",
        title_en="Executive Director",
        title_cn="执行董事",
        capacities=[
            Capacity(role="issuer_representative"),
            Capacity(role="executive_director", title_en_override="Executive Director", title_cn_override="执行董事"),
            Capacity(
                role="senior_management",
                title_en_override="Chief Executive Officer and Chief Financial Officer",
                title_cn_override="首席执行官及财务总监",
            ),
        ],
    )
    return ProjectData(
        project_name="Project Test",
        issuer_entity_id="issuer",
        issuer_counsel=Counsel(name="Issuer Counsel", abbreviation="JTHK"),
        sponsor_counsel=Counsel(name="Sponsor Counsel", abbreviation="ZLHK"),
        entities=[
            Entity(
                id="issuer",
                name_en="Test Issuer Limited",
                name_cn="测试发行人有限公司",
                entity_type="issuer",
            )
        ],
        people=[person],
    )


def comprehensive_project():
    project = ProjectData(
        project_name="Project Bold",
        issuer_entity_id="issuer",
        issuer_counsel=Counsel(name="Issuer Counsel", abbreviation="JTHK"),
        sponsor_counsel=Counsel(name="Sponsor Counsel", abbreviation="ZLHK"),
        entities=[
            Entity(
                id="issuer",
                name_en="Bold Issuer Limited",
                name_cn="加粗发行人有限公司",
                entity_type="issuer",
            ),
            Entity(
                id="cs1",
                name_en="Bold Shareholder Limited",
                name_cn="加粗控股股东有限公司",
                entity_type="controlling_shareholder",
            ),
        ],
        people=[
            Person(
                id="director",
                name_en="Director Alpha",
                name_cn="董事甲",
                title_en="Executive Director",
                title_cn="执行董事",
                capacities=[
                    Capacity(role="issuer_representative"),
                    Capacity(role="executive_director"),
                ],
            ),
            Person(
                id="senior",
                name_en="Senior Beta",
                name_cn="高管乙",
                title_en="Chief Financial Officer",
                title_cn="首席财务官",
                capacities=[Capacity(role="senior_management")],
            ),
            Person(
                id="secretary",
                name_en="Secretary Gamma",
                name_cn="秘书丙",
                title_en="Joint Company Secretary",
                title_cn="联席公司秘书",
                capacities=[Capacity(role="joint_company_secretary")],
            ),
            Person(
                id="former",
                name_en="Former Delta",
                name_cn="离任丁",
                current_status="former",
                capacities=[Capacity(role="former_director")],
            ),
            Person(
                id="shareholder",
                name_en="Representative Epsilon",
                name_cn="代表戊",
                capacities=[
                    Capacity(
                        role="controlling_shareholder_representative",
                        represented_entity_id="cs1",
                        title_en_override="Director",
                        title_cn_override="董事",
                    )
                ],
            ),
        ],
    )
    project.options.include_senior_management_training = True
    project.options.include_optional_senior_management_training_confirmation = True
    return project


def body_paragraphs(doc):
    yield from doc.paragraphs
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def named_value_occurrences_are_bold(doc, value):
    found = False
    for paragraph in body_paragraphs(doc):
        text = "".join(run.text for run in paragraph.runs)
        start = 0
        while value and (index := text.find(value, start)) >= 0:
            found = True
            flags = []
            for run in paragraph.runs:
                flags.extend([run.bold is True] * len(run.text))
            assert all(flags[index:index + len(value)]), (
                f"Expected named value {value!r} to be bold in paragraph {text!r}"
            )
            start = index + len(value)
    return found


def test_titles_merge_across_director_and_senior_roles():
    project = sample_project()
    person = project.people[0]
    title_en, title_cn = _person_titles(person, person.capacities[1])
    assert title_en == "Executive Director; Chief Executive Officer and Chief Financial Officer"
    assert title_cn == "执行董事；首席执行官及财务总监"


def test_controlling_shareholder_titles_remain_entity_specific():
    person = Person(
        id="p2",
        name_en="Representative",
        title_en="Group Officer",
        capacities=[
            Capacity(
                role="controlling_shareholder_representative",
                represented_entity_id="cs1",
                title_en_override="Chairman",
            ),
            Capacity(
                role="controlling_shareholder_representative",
                represented_entity_id="cs2",
                title_en_override="Director",
            ),
        ],
    )
    assert _person_titles(person, person.capacities[0])[0] == "Chairman"
    assert _person_titles(person, person.capacities[1])[0] == "Director"


def test_checklist_header_contains_complete_title():
    project = sample_project()
    doc = build_checklist(project)
    header_text = doc.tables[0].rows[0].cells[1].text
    assert "Mr. Zhang Yu (张宇)" in header_text
    assert "Executive Director; Chief Executive Officer and Chief Financial Officer" in header_text
    assert "执行董事；首席执行官及财务总监" in header_text


def test_every_generated_document_has_a_usage_footer():
    project = sample_project()
    for item in checklist_items(project):
        if item.rule.scope == "checklist_only":
            continue
        doc = build_signing_document(project, item.person, item.capacity, item.rule.key)
        assert doc is not None
        footer_text = "\n".join(p.text for p in doc.sections[0].footer.paragraphs)
        assert footer_text.startswith("〔签字页（")
        assert footer_text.endswith("）〕")
        if item.rule.key == "individual_litigation":
            assert footer_text == "〔签字页（诉讼调查结果确认函）〕"


def test_all_signing_templates_keep_usage_in_footer_and_bold_named_values():
    project = comprehensive_project()
    named_values = [
        value
        for person in project.people
        for value in (person.name_en, person.name_cn)
        if value
    ] + [
        value
        for entity in project.entities
        for value in (entity.name_en, entity.name_cn)
        if value
    ]

    generated_keys = set()
    for item in checklist_items(project):
        if item.rule.scope == "checklist_only":
            continue
        doc = build_signing_document(project, item.person, item.capacity, item.rule.key)
        assert doc is not None
        generated_keys.add(item.rule.template_family)

        body_text = "\n".join(paragraph.text for paragraph in body_paragraphs(doc))
        assert "签字页" not in body_text
        found_values = [named_value_occurrences_are_bold(doc, value) for value in named_values]
        assert any(found_values)

    assert generated_keys == {
        "corporate_general",
        "corporate_general_variants",
        "corporate_general_variants_one_each",
        "corporate_zlhk",
        "individual_general_variants",
        "individual_zlhk",
        "individual_zlhk_no_title",
        "individual_questionnaire_cn",
        "corporate_questionnaire_cn",
        "corporate_cover_cn",
        "director_training_confirmation_cn",
        "senior_training_confirmation_cn",
        "training_test_bilingual",
        "ddq_current",
        "former_director_ddq",
        "training_attendance",
    }


def test_issuer_pack_uses_checklist_references_and_reference_folder_shape():
    project = sample_project()
    payload = generate_pack(project, side="issuer")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = archive.namelist()

    docx_names = [name for name in names if name.endswith(".docx")]
    signing_files = [name for name in docx_names if "A. Mr. Zhang Yu (张宇)/" in name]
    refs = [name.rsplit("/", 1)[-1].split(".", 1)[0] for name in signing_files]
    assert refs == ["A6", "A7", "A8", "A9", "A14", "A15", "A16"]
    assert all(len(name.split("/")) == 3 for name in signing_files)
    assert any("A6. General signing pages - Test Issuer Limited.docx" in name for name in signing_files)
    assert any("A14. General signing pages - Zhang Yu 张宇.docx" in name for name in signing_files)
    assert any(name.endswith("/Generation Manifest.txt") for name in names)
