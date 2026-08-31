from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from schemas import Capacity, Entity, Person, ProjectData
from rules import (
    ChecklistItem,
    ROLE_LABELS_CN,
    checklist_items,
    docs_for_capacity,
    effective_capacities,
)


DARK_BLUE = "213E6A"
LIGHT_BLUE = "AFC4E5"
CN_FONT = "Songti SC"


FILENAME_LABELS = {
    "working_capital": "Company working capital confirmation",
    "company_b2b": "Company A1 back-to-back confirmation",
    "company_litigation": "Background and litigation confirmation",
    "csrc_indemnity": "CSRC indemnity letter",
    "company_general": "General signing pages",
    "prospectus_cover": "Prospectus cover confirmation",
    "training_attendance": "DSM training attendance form",
    "director_training_confirmation": "董事培训确认函",
    "senior_training_confirmation_optional": "高级管理人员培训确认函",
    "training_test": "DSM training test signature page",
    "director_ddq": "Director DDQ signature page",
    "director_senior_ddq": "Director and senior management DDQ signature page",
    "senior_ddq": "Senior management DDQ signature page",
    "ed_b2b": "Executive director A1 back-to-back confirmation",
    "ned_b2b": "Non-executive director A1 back-to-back confirmation",
    "ined_b2b": "Independent non-executive director A1 back-to-back confirmation",
    "senior_b2b": "Senior management A1 back-to-back confirmation",
    "individual_litigation": "Background and litigation confirmation",
    "individual_general": "General signing pages",
    "individual_connected": "关连人士问卷",
    "individual_competing": "同业竞争问卷",
    "jcs_litigation": "Background and litigation confirmation",
    "jcs_general": "General signing pages - Joint Company Secretary",
    "former_ddq": "Former director DDQ signature page",
    "former_litigation": "Background and litigation confirmation",
    "cs_b2b": "Controlling shareholder A1 back-to-back confirmation",
    "cs_litigation": "Background and litigation confirmation",
    "cs_general": "General signing pages",
    "cs_connected": "关连人士问卷",
    "cs_competing": "同业竞争问卷",
}


def safe_filename(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", "_", value).strip().rstrip(".")
    return value[:120] or "document"


def _set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def _set_cell_margins(cell, top=80, start=90, bottom=80, end=90):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tcMar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def _set_east_asia_font(run, font_name: str) -> None:
    resolved_font = CN_FONT if font_name == "SimSun" else font_name
    run.font.name = resolved_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.rFonts
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), resolved_font)


def _style_run(run, bold=False, size=11, color=None, font="Times New Roman"):
    _set_east_asia_font(run, font)
    run.font.bold = bold
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def _add_para(doc, text="", align=WD_ALIGN_PARAGRAPH.LEFT, bold=False, size=11, font="Times New Roman", space_after=4):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    _style_run(r, bold=bold, size=size, font=font)
    return p


def _add_rich_para(
    doc,
    parts: list[tuple[str, bool]],
    align=WD_ALIGN_PARAGRAPH.LEFT,
    size=11,
    font="Times New Roman",
    space_after=4,
):
    """Add one paragraph while limiting bold styling to named values."""
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.0
    for text, bold in parts:
        if not text:
            continue
        run = p.add_run(text)
        _style_run(run, bold=bold, size=size, font=font)
    return p


def _add_signature_line(doc, width_chars=36):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run("_" * width_chars)
    _style_run(r, size=11)
    return p


def _add_page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def _base_doc() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    styles = doc.styles
    styles["Normal"].font.name = "Times New Roman"
    styles["Normal"].font.size = Pt(11)
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
    return doc


def _merge_title_values(values: list[str], separator: str) -> str:
    merged: list[str] = []
    for raw in values:
        value = re.sub(r"\s+", " ", (raw or "").strip())
        if not value:
            continue
        normalized = value.casefold()
        skip = False
        for index, existing in enumerate(merged):
            existing_normalized = existing.casefold()
            if normalized == existing_normalized or normalized in existing_normalized:
                skip = True
                break
            if existing_normalized in normalized:
                merged[index] = value
                skip = True
                break
        if not skip:
            merged.append(value)
    return separator.join(merged)


def _person_titles(person: Person, capacity: Capacity) -> tuple[str, str]:
    if capacity.role == "controlling_shareholder_representative":
        # A representative may hold different offices at different entities.
        # Keep those titles scoped to the represented entity.
        return (
            capacity.title_en_override or person.title_en,
            capacity.title_cn_override or person.title_cn,
        )

    issuer_side_capacities = [
        item for item in person.capacities
        if item.role != "controlling_shareholder_representative"
    ]
    return (
        _merge_title_values(
            [person.title_en] + [item.title_en_override or "" for item in issuer_side_capacities],
            "; ",
        ),
        _merge_title_values(
            [person.title_cn] + [item.title_cn_override or "" for item in issuer_side_capacities],
            "；",
        ),
    )


def _checklist_titles(person: Person) -> tuple[str, str]:
    issuer_side = [
        item for item in person.capacities
        if item.role != "controlling_shareholder_representative"
    ]
    return (
        _merge_title_values([person.title_en] + [c.title_en_override or "" for c in issuer_side], "; "),
        _merge_title_values([person.title_cn] + [c.title_cn_override or "" for c in issuer_side], "；"),
    )


def _set_usage_footer(doc: Document, purpose_cn: str) -> None:
    label = purpose_cn.strip()
    if not label:
        return
    footer_text = f"〔签字页（{label}）〕"
    for section in doc.sections:
        section.footer_distance = Cm(0.8)
        paragraph = section.footer.paragraphs[0]
        paragraph.text = ""
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(footer_text)
        _style_run(run, size=9, font="SimSun")


def _entity_map(project: ProjectData):
    return {e.id: e for e in project.entities}


def _issuer(project: ProjectData) -> Entity:
    em = _entity_map(project)
    return em.get(project.issuer_entity_id) or Entity(id="issuer", entity_type="issuer")


def _represented_entity(project: ProjectData, capacity: Capacity) -> Entity:
    em = _entity_map(project)
    if capacity.role == "issuer_representative":
        return _issuer(project)
    return em.get(capacity.represented_entity_id or "") or Entity(id="unknown")


def _repeat_pages(page_builder, copies: int) -> Document:
    doc = _base_doc()
    for i in range(copies):
        if i:
            _add_page_break(doc)
        page_builder(doc)
    return doc


def _corporate_zlhk_page(doc: Document, entity: Entity, person: Person, capacity: Capacity):
    title_en, title_cn = _person_titles(person, capacity)
    _add_para(doc, "For and on behalf of")
    _add_para(doc, entity.name_en, bold=True)
    _add_para(doc, "代表", font="SimSun")
    _add_para(doc, entity.name_cn, bold=True, font="SimSun")
    _add_para(doc, "", space_after=8)
    _add_signature_line(doc)
    _add_rich_para(doc, [("Name: ", False), (person.name_en, True)])
    _add_rich_para(doc, [("姓名：", False), (person.name_cn, True)], font="SimSun")
    _add_para(doc, f"Title: {title_en}")
    _add_para(doc, f"职位: {title_cn}", font="SimSun")


def _individual_zlhk_page(doc: Document, person: Person, capacity: Capacity, include_title=True):
    title_en, title_cn = _person_titles(person, capacity)
    _add_para(doc, "", space_after=8)
    _add_signature_line(doc)
    _add_rich_para(doc, [("Name: ", False), (person.name_en, True)])
    _add_rich_para(doc, [("姓名：", False), (person.name_cn, True)], font="SimSun")
    if include_title:
        _add_para(doc, f"Title: {title_en}")
        _add_para(doc, f"职位: {title_cn}", font="SimSun")


def _corporate_general_variants_doc(entity: Entity, person: Person, capacity: Capacity, one_each: bool = False) -> Document:
    doc = _base_doc()
    title_en, title_cn = _person_titles(person, capacity)
    variants = [
        ("en", 1 if one_each else 2),
        ("cn", 1 if one_each else 2),
        ("bi", 1 if one_each else 2),
    ]
    first = True
    for variant, count in variants:
        for _ in range(count):
            if not first:
                _add_page_break(doc)
            first = False
            if variant == "en":
                _add_para(doc, "For and on behalf of")
                _add_para(doc, entity.name_en, bold=True)
                _add_para(doc, "", space_after=12)
                _add_signature_line(doc)
                _add_rich_para(doc, [
                    ("Name: ", False),
                    (person.name_en, True),
                    (" (", False),
                    (person.name_cn, True),
                    (")", False),
                ])
                _add_para(doc, f"Title: {title_en}")
            elif variant == "cn":
                _add_para(doc, "代表", font="SimSun")
                _add_para(doc, entity.name_en, bold=True, font="Times New Roman")
                _add_para(doc, entity.name_cn, bold=True, font="SimSun")
                _add_para(doc, "", space_after=12)
                _add_signature_line(doc)
                _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
                _add_para(doc, f"职位: {title_cn}", font="SimSun")
            else:
                _add_para(doc, "For and on behalf of")
                _add_para(doc, entity.name_en, bold=True)
                _add_para(doc, "代表", font="SimSun")
                _add_para(doc, entity.name_cn, bold=True, font="SimSun")
                _add_para(doc, "", space_after=12)
                _add_signature_line(doc)
                _add_rich_para(doc, [("Name: ", False), (person.name_en, True)])
                _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
                _add_para(doc, f"Title: {title_en}")
                _add_para(doc, f"职位: {title_cn}", font="SimSun")
    return doc


def _individual_general_variants_doc(person: Person, capacity: Capacity) -> Document:
    doc = _base_doc()
    title_en, title_cn = _person_titles(person, capacity)
    pages = [
        ("en_title",), ("cn_title",), ("bi_title",), ("en_no_title",), ("cn_no_title",),
    ]
    for idx, (variant,) in enumerate(pages):
        if idx:
            _add_page_break(doc)
        _add_signature_line(doc)
        if variant == "en_title":
            _add_rich_para(doc, [
                ("Name: ", False),
                (person.name_en, True),
                (" (", False),
                (person.name_cn, True),
                (")", False),
            ])
            _add_para(doc, f"Title: {title_en}")
        elif variant == "cn_title":
            _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
            _add_para(doc, f"职位: {title_cn}", font="SimSun")
        elif variant == "bi_title":
            _add_rich_para(doc, [("Name: ", False), (person.name_en, True)])
            _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
            _add_para(doc, f"Title: {title_en}")
            _add_para(doc, f"职位: {title_cn}", font="SimSun")
        elif variant == "en_no_title":
            _add_rich_para(doc, [
                ("Name: ", False),
                (person.name_en, True),
                (" (", False),
                (person.name_cn, True),
                (")", False),
            ])
        else:
            _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
    return doc


def _questionnaire_individual_doc(person: Person, copies: int = 1) -> Document:
    return _repeat_pages(
        lambda d: _add_rich_para(d, [("姓名: ", False), (person.name_cn, True)], font="SimSun"),
        copies,
    )


def _questionnaire_corporate_doc(entity: Entity, person: Person, capacity: Capacity, copies: int = 1) -> Document:
    _, title_cn = _person_titles(person, capacity)
    def builder(d):
        _add_para(d, "代表", font="SimSun")
        _add_para(d, entity.name_cn, bold=True, font="SimSun")
        _add_rich_para(d, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
        _add_para(d, f"职位: {title_cn}", font="SimSun")
    return _repeat_pages(builder, copies)


def _cover_confirmation_doc(entity: Entity, person: Person, capacity: Capacity) -> Document:
    _, title_cn = _person_titles(person, capacity)
    doc = _base_doc()
    _add_para(doc, "为及代表", font="SimSun")
    _add_para(doc, entity.name_cn, bold=True, font="SimSun")
    _add_para(doc, "", space_after=10)
    _add_signature_line(doc)
    _add_rich_para(doc, [("姓名: ", False), (person.name_cn, True)], font="SimSun")
    _add_para(doc, f"职位: {title_cn}", font="SimSun")
    return doc


def _director_training_confirmation_doc(project: ProjectData, person: Person, capacity: Capacity) -> Document:
    issuer = _issuer(project)
    _, title_cn = _person_titles(person, capacity)
    role_cn = {
        "executive_director": "执行董事",
        "non_executive_director": "非执行董事",
        "independent_non_executive_director": "独立非执行董事",
    }.get(capacity.role, "董事")
    doc = _base_doc()
    _add_para(doc, "董事确认函", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14, font="SimSun")
    text1_tail = (
        f"）之{role_cn}，本人谨此确认，根据《香港联合交易所有限公司证券上市规则》第3.09D条，"
        "本人已接受由有资格就香港法律提供意见的律师事务所提供的新任上市发行人董事培训。"
    )
    text2 = (
        "本人特此确认已知晓并明白《香港联合交易所有限公司证券上市规则》中所有适用于本人作为上市发行人董事的规定，"
        "以及向香港联合交易所有限公司作出虚假声明或提供虚假信息所可能引致的后果。"
    )
    _add_rich_para(doc, [
        ("本人为 ", False),
        (issuer.name_en, True),
        ("（", False),
        (issuer.name_cn, True),
        (text1_tail, False),
    ], font="SimSun", space_after=10)
    _add_para(doc, text2, font="SimSun", space_after=18)
    _add_para(doc, "签署：____________________________", font="SimSun", space_after=8)
    _add_rich_para(doc, [("姓名：", False), (person.name_cn, True)], font="SimSun", space_after=8)
    _add_para(doc, "日期：", font="SimSun")
    return doc


def _senior_training_confirmation_doc(project: ProjectData, person: Person, capacity: Capacity) -> Document:
    issuer = _issuer(project)
    doc = _base_doc()
    _add_para(doc, "高级管理人员培训确认函", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14, font="SimSun")
    text1_tail = "）之高级管理人员，本人谨此确认，已接受有关香港上市规则及上市发行人持续合规要求的培训。"
    text2 = "本人特此确认已知晓并明白培训中所说明的适用于本人履行高级管理人员职责的相关要求。"
    _add_rich_para(doc, [
        ("本人为 ", False),
        (issuer.name_en, True),
        ("（", False),
        (issuer.name_cn, True),
        (text1_tail, False),
    ], font="SimSun", space_after=10)
    _add_para(doc, text2, font="SimSun", space_after=18)
    _add_para(doc, "签署：____________________________", font="SimSun", space_after=8)
    _add_rich_para(doc, [("姓名：", False), (person.name_cn, True)], font="SimSun", space_after=8)
    _add_para(doc, "日期：", font="SimSun")
    return doc


def _training_test_doc(person: Person, capacity: Capacity, copies: int) -> Document:
    title_en, title_cn = _person_titles(person, capacity)
    def builder(d):
        _add_signature_line(d)
        _add_rich_para(d, [("姓名：", False), (person.name_cn, True)], font="SimSun")
        _add_rich_para(d, [("Name: ", False), (person.name_en, True)])
        _add_para(d, f"职务：{title_cn}", font="SimSun")
        _add_para(d, f"Title: {title_en}")
    return _repeat_pages(builder, copies)


def _ddq_doc(project: ProjectData, person: Person, capacity: Capacity, copies: int, former=False) -> Document:
    issuer = _issuer(project)
    title_en, title_cn = _person_titles(person, capacity)
    role_cn = {
        "executive_director": "执行董事",
        "non_executive_director": "非执行董事",
        "independent_non_executive_director": "独立非执行董事",
        "senior_management": "高级管理人员",
        "former_director": "离任董事",
    }.get(capacity.role, "相关人员")

    def builder(d):
        if former:
            _add_signature_line(d)
            _add_rich_para(d, [("姓名：", False), (person.name_cn, True)], font="SimSun")
            _add_rich_para(d, [("Name: ", False), (person.name_en, True)])
            return
        _add_para(d, f"{project.project_name}", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font="SimSun")
        _add_para(d, f"尽职调查问卷  {role_cn}", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font="SimSun", space_after=10)
        _add_para(d, "确认书", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font="SimSun", space_after=8)
        body = (
            f"本人是拟上市公司之{role_cn}，在此确认就本问卷所提供的回答是真实并完整的。本人了解并同意保荐人将会依赖本人在本问卷提供的答案及日后提供的额外信息，"
            "并在本人发现已提供的答案有任何变更时尽快作出书面通知。"
        )
        _add_para(d, body, font="SimSun", space_after=14)
        _add_rich_para(d, [
            ("姓名（中英文正楷）：", False),
            (person.name_cn, True),
            (" ", False),
            (person.name_en, True),
        ], font="SimSun", space_after=8)
        _add_para(d, "签名：____________________________", font="SimSun", space_after=8)
        _add_para(d, "日期：", font="SimSun")
    return _repeat_pages(builder, copies)


def _training_attendance_doc(project: ProjectData) -> Document:
    issuer = _issuer(project)
    doc = _base_doc()
    _add_para(doc, issuer.name_en, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12)
    _add_para(doc, issuer.name_cn, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12, font="SimSun")
    _add_para(doc, "Attendance Sheet for Directors and Senior Management Training on Rules Governing the Listing of Securities on The Stock Exchange of Hong Kong Limited", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
    _add_para(doc, "香港上市规则董事及高级管理人员培训签到表", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11, font="SimSun", space_after=10)

    director_roles = {"executive_director", "non_executive_director", "independent_non_executive_director"}
    directors = [p for p in project.people if any(c.role in director_roles for c in p.capacities)]
    senior = [
        p for p in project.people
        if any(c.role == "senior_management" for c in p.capacities)
        and not any(c.role in director_roles for c in p.capacities)
    ] if project.options.include_senior_management_training else []

    def add_group(title_en, title_cn, people):
        _add_para(doc, f"{title_en} {title_cn}", bold=True, font="SimSun", space_after=4)
        table = doc.add_table(rows=1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        headers = ["Name\n姓名", "Signature\n签名"]
        for i, h in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = h
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for r in p.runs:
                    _style_run(r, bold=True, font="SimSun")
        for person in people:
            row = table.add_row().cells
            row[0].text = f"{person.name_en} {person.name_cn}".strip()
            row[1].text = ""
            for c in row:
                _set_cell_margins(c)
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragraph in c.paragraphs:
                    for run in paragraph.runs:
                        _style_run(run, bold=(c is row[0]), font="SimSun")
        _add_para(doc, "", space_after=6)

    add_group("Directors", "董事", directors)
    if senior:
        add_group("Senior Management", "高级管理人员", senior)
    return doc


def build_signing_document(project: ProjectData, person: Person, capacity: Capacity, rule_key: str) -> Document | None:
    rule = next((r for r in docs_for_capacity(project, person, capacity) if r.key == rule_key), None)
    if not rule or rule.scope == "checklist_only":
        return None
    entity = _represented_entity(project, capacity)
    tf = rule.template_family
    doc = None
    if tf == "corporate_general_variants":
        doc = _corporate_general_variants_doc(entity, person, capacity, one_each=False)
    elif tf == "corporate_general_variants_one_each":
        doc = _corporate_general_variants_doc(entity, person, capacity, one_each=True)
    elif tf == "corporate_general":
        doc = _corporate_general_variants_doc(entity, person, capacity, one_each=True)
    elif tf == "individual_general_variants":
        doc = _individual_general_variants_doc(person, capacity)
    elif tf == "corporate_zlhk":
        doc = _repeat_pages(lambda d: _corporate_zlhk_page(d, entity, person, capacity), rule.copies)
    elif tf == "individual_zlhk":
        doc = _repeat_pages(lambda d: _individual_zlhk_page(d, person, capacity, True), rule.copies)
    elif tf == "individual_zlhk_no_title":
        doc = _repeat_pages(lambda d: _individual_zlhk_page(d, person, capacity, False), rule.copies)
    elif tf == "individual_questionnaire_cn":
        doc = _questionnaire_individual_doc(person, rule.copies)
    elif tf == "corporate_questionnaire_cn":
        doc = _questionnaire_corporate_doc(entity, person, capacity, rule.copies)
    elif tf == "corporate_cover_cn":
        doc = _cover_confirmation_doc(entity, person, capacity)
    elif tf == "director_training_confirmation_cn":
        doc = _director_training_confirmation_doc(project, person, capacity)
    elif tf == "senior_training_confirmation_cn":
        doc = _senior_training_confirmation_doc(project, person, capacity)
    elif tf == "training_test_bilingual":
        doc = _training_test_doc(person, capacity, rule.copies)
    elif tf == "ddq_current":
        doc = _ddq_doc(project, person, capacity, rule.copies, former=False)
    elif tf == "former_director_ddq":
        doc = _ddq_doc(project, person, capacity, rule.copies, former=True)
    elif tf == "training_attendance":
        doc = _training_attendance_doc(project)

    if doc:
        _set_usage_footer(doc, rule.footer_label_cn or rule.name_cn)
    return doc


def _counsel_abbr(project: ProjectData, side: str) -> str:
    counsel = project.issuer_counsel if side == "issuer" else project.sponsor_counsel
    return counsel.abbreviation or ("Issuer Counsel" if side == "issuer" else "Sponsor Counsel")


def build_checklist(project: ProjectData) -> Document:
    doc = _base_doc()
    sec = doc.sections[0]
    sec.left_margin = Cm(1.6)
    sec.right_margin = Cm(1.6)
    sec.top_margin = Cm(1.6)
    sec.bottom_margin = Cm(1.6)

    if project.project_name.strip():
        _add_para(doc, project.project_name.strip(), align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=14)
    _add_para(doc, project.options.checklist_title_en, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12)
    _add_para(doc, project.options.checklist_title_cn, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=12, font="SimSun", space_after=10)

    all_items = checklist_items(project)
    for person_index, person in enumerate(project.people):
        person_items = [item for item in all_items if item.person_index == person_index]
        label = person_items[0].person_label if person_items else _alpha_label(person_index)
        table = doc.add_table(rows=1, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        widths = [Cm(1.5), Cm(10.2), Cm(3.0), Cm(3.2)]
        for i, w in enumerate(widths):
            table.columns[i].width = w
        hdr = table.rows[0].cells
        hdr[0].text = f"{label}."
        hdr[1].text = _display_person(person)
        hdr[2].text = "负责方\nResponsible Party"
        hdr[3].text = "需签署的数量\nNo. of Copies"
        for cell in hdr:
            _set_cell_shading(cell, DARK_BLUE)
            _set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if cell is not hdr[1] else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    _style_run(r, bold=True, color="FFFFFF", font="SimSun")

        for capacity_index, capacity in effective_capacities(person):
            capacity_items = [
                item for item in person_items
                if item.capacity_index == capacity_index
            ]
            if not capacity_items:
                continue
            entity = capacity_items[0].entity

            role_row = table.add_row().cells
            merged = role_row[0].merge(role_row[3])
            role_text = ROLE_LABELS_CN[capacity.role]
            if entity:
                role_text += f"，代表 {entity.name_en} ({entity.name_cn})"
            merged.text = role_text
            _set_cell_shading(merged, LIGHT_BLUE)
            for p in merged.paragraphs:
                for r in p.runs:
                    _style_run(r, bold=True, font="SimSun")
            _set_cell_margins(merged)

            for item in capacity_items:
                rule = item.rule
                cells = table.add_row().cells
                cells[0].text = f"{item.item_number}."
                cells[1].text = f"{rule.name_cn}\n({rule.name_en})"
                cells[2].text = _counsel_abbr(project, rule.responsible_side)
                copies_text = str(rule.copies)
                if rule.key == "company_general":
                    copies_text += "\n(中、英、中英文各 x2)"
                elif rule.key == "cs_general":
                    copies_text += "\n(中、英、中英文各 x1)"
                elif rule.key in {"individual_general", "jcs_general"}:
                    copies_text += "\n(中、英、中英文连职位各 x1；中、英无职位各 x1)"
                elif rule.scope == "checklist_only":
                    copies_text += "\n(电子系统生成)"
                cells[3].text = copies_text
                for c in cells:
                    _set_cell_margins(c)
                    c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    for p in c.paragraphs:
                        p.paragraph_format.space_after = Pt(0)
                        for r in p.runs:
                            _style_run(r, size=10, font="SimSun")
                cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cells[3].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_para(doc, "", space_after=5)

    return doc


def _display_person(person: Person) -> str:
    display = _display_person_name(person)
    title_en, title_cn = _checklist_titles(person)
    if title_en:
        display += f"\n{title_en}"
    if title_cn:
        display += f"\n{title_cn}"
    return display


def _display_person_name(person: Person) -> str:
    prefix = (person.salutation + " ") if person.salutation else ""
    return f"{prefix}{person.name_en} ({person.name_cn})".strip()


def _alpha_label(index: int) -> str:
    result = ""
    n = index
    while True:
        result = chr(ord("A") + n % 26) + result
        n = n // 26 - 1
        if n < 0:
            break
    return result


def doc_to_bytes(doc: Document) -> bytes:
    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()


def checklist_download_filename(project: ProjectData, generated_at: datetime | None = None) -> str:
    stamp = (generated_at or datetime.now()).strftime("%Y%m%d")
    return safe_filename(f"{project.project_name} - A1 Signing Master Checklist ({stamp})") + ".docx"


def pack_root_name(project: ProjectData, side: str, generated_at: datetime | None = None) -> str:
    generated_at = generated_at or datetime.now()
    if side == "issuer":
        side_label = _counsel_abbr(project, "issuer")
    elif side == "sponsor":
        side_label = _counsel_abbr(project, "sponsor")
    else:
        side_label = "ALL"
    return safe_filename(
        f"{project.project_name} - A1 signing pages - {side_label} {generated_at.strftime('%m%d')}"
    )


def pack_download_filename(project: ProjectData, side: str, generated_at: datetime | None = None) -> str:
    return pack_root_name(project, side, generated_at) + ".zip"


def _item_subject(project: ProjectData, item: ChecklistItem) -> str:
    if item.rule.scope == "project":
        return project.project_name
    if item.rule.scope == "entity" and item.entity:
        return item.entity.name_en or item.entity.name_cn
    return " ".join(part for part in [item.person.name_en, item.person.name_cn] if part).strip()


def _item_filename(project: ProjectData, item: ChecklistItem) -> str:
    label = FILENAME_LABELS.get(item.rule.key, item.rule.name_en)
    subject = _item_subject(project, item)
    if item.rule.key == "training_attendance":
        stem = f"{subject} - {label}"
    else:
        stem = f"{label} - {subject}" if subject else label
    if item.rule.key == "cs_general":
        stem += " (CS)"
    return f"{item.reference}. {safe_filename(stem)}.docx"


def generate_pack(project: ProjectData, side: str = "all") -> bytes:
    """Generate a zip containing checklist plus signing pages for the selected side."""
    generated_at = datetime.now()
    zbio = io.BytesIO()
    root = pack_root_name(project, side, generated_at)
    items = checklist_items(project)

    with zipfile.ZipFile(zbio, "w", zipfile.ZIP_DEFLATED) as zf:
        checklist_name = checklist_download_filename(project, generated_at)
        zf.writestr(f"{root}/{checklist_name}", doc_to_bytes(build_checklist(project)))

        manifest_lines = [
            f"Project: {project.project_name}",
            f"Generated: {generated_at.isoformat(timespec='seconds')}",
            f"Scope: {side}",
            "",
        ]

        for item in items:
            rule = item.rule
            manifest_lines.append(
                f"{item.reference} | {item.person.name_en} | {item.capacity.role} | "
                f"{rule.name_en} | {_counsel_abbr(project, rule.responsible_side)} | x{rule.copies}"
            )
            if rule.scope == "checklist_only":
                continue
            if side != "all" and rule.responsible_side != side:
                continue

            doc = build_signing_document(project, item.person, item.capacity, rule.key)
            if not doc:
                continue
            person_folder = safe_filename(
                f"{item.person_label}. {_display_person_name(item.person)}"
            )
            name = f"{root}/{person_folder}/{_item_filename(project, item)}"
            zf.writestr(name, doc_to_bytes(doc))

        zf.writestr(
            f"{root}/Generation Manifest.txt",
            "\n".join(manifest_lines).encode("utf-8"),
        )
    return zbio.getvalue()
