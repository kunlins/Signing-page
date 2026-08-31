from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

from schemas import Capacity, Entity, Person, ProjectData


@dataclass(frozen=True)
class DocumentRule:
    key: str
    name_cn: str
    name_en: str
    responsible_side: str
    copies: int = 1
    scope: str = "person"  # person, entity, project, checklist_only
    template_family: str = "generic"
    mandatory: bool = True
    note_cn: str = ""
    footer_label_cn: str = ""


@dataclass(frozen=True)
class ChecklistItem:
    person_index: int
    capacity_index: int
    document_index: int
    person_label: str
    item_number: int
    reference: str
    person: Person
    capacity: Capacity
    entity: Optional[Entity]
    rule: DocumentRule


RULES: dict[str, DocumentRule] = {
    "m103": DocumentRule(
        "m103", "M103 表格 (A1 表格) 发行人的承诺", "Form M103 (Form A1) (e-form) issuer's undertaking",
        "issuer", 1, "checklist_only", "none", True,
        "递交 A1 申请时由电子系统生成，签字包不生成 Word。",
    ),
    "working_capital": DocumentRule(
        "working_capital", "公司向保荐人确认营运资金充足的确认函", "Company's Confirmation Letter to the Sponsor Regarding Sufficiency of Working Capital",
        "sponsor", 1, "entity", "corporate_general",
    ),
    "company_b2b": DocumentRule(
        "company_b2b", "上市公司之背对背确认函", "Company's A1 back-to-back confirmations",
        "sponsor", 2, "entity", "corporate_zlhk",
    ),
    "company_litigation": DocumentRule(
        "company_litigation", "背景及诉讼查册确认函（代表公司及所有并表集团公司）", "Confirmations regarding background and litigation search results",
        "sponsor", 2, "entity", "corporate_zlhk", footer_label_cn="诉讼调查结果确认函",
    ),
    "csrc_indemnity": DocumentRule(
        "csrc_indemnity", "上市公司出具的中国证监会弥偿契据", "CSRC indemnity letter from the Company",
        "sponsor", 1, "entity", "corporate_general",
    ),
    "company_general": DocumentRule(
        "company_general", "公司通用签字页", "General Purpose Signing Pages Company",
        "issuer", 6, "entity", "corporate_general_variants",
    ),
    "prospectus_cover": DocumentRule(
        "prospectus_cover", "招股说明书封面确认函", "Prospectus cover confirmation",
        "issuer", 1, "entity", "corporate_cover_cn",
    ),
    "training_attendance": DocumentRule(
        "training_attendance", "董高培训签到表", "DSM training attendance form",
        "issuer", 1, "project", "training_attendance",
    ),
    "director_training_confirmation": DocumentRule(
        "director_training_confirmation", "董事确认函（董高培训）", "Director's confirmation (DSM training)",
        "issuer", 1, "person", "director_training_confirmation_cn",
    ),
    "training_test": DocumentRule(
        "training_test", "董高培训测试签署", "DSM training test signature page",
        "sponsor", 2, "person", "training_test_bilingual",
    ),
    "director_ddq": DocumentRule(
        "director_ddq", "董事尽调问卷签字页", "Director due diligence questionnaire signature page",
        "sponsor", 2, "person", "ddq_current",
    ),
    "director_senior_ddq": DocumentRule(
        "director_senior_ddq", "董事及高管尽调问卷签字页", "Director and senior management due diligence questionnaire signature page",
        "sponsor", 2, "person", "ddq_current",
    ),
    "senior_ddq": DocumentRule(
        "senior_ddq", "高管尽调问卷签字页", "Senior management due diligence questionnaire signature page",
        "sponsor", 2, "person", "ddq_current",
    ),
    "ed_b2b": DocumentRule(
        "ed_b2b", "执行董事之背对背确认函", "ED's A1 back-to-back confirmations",
        "sponsor", 2, "person", "individual_zlhk",
    ),
    "ned_b2b": DocumentRule(
        "ned_b2b", "非执行董事之背对背确认函", "NED's A1 back-to-back confirmations",
        "sponsor", 2, "person", "individual_zlhk",
    ),
    "ined_b2b": DocumentRule(
        "ined_b2b", "独立非执行董事之背对背确认函", "INED's A1 back-to-back confirmations",
        "sponsor", 2, "person", "individual_zlhk",
    ),
    "senior_b2b": DocumentRule(
        "senior_b2b", "高管之背对背确认函", "Senior Management's A1 back-to-back confirmations",
        "sponsor", 2, "person", "individual_zlhk",
    ),
    "individual_litigation": DocumentRule(
        "individual_litigation", "背景及诉讼查册确认函", "Confirmations regarding background and litigation search results",
        "sponsor", 2, "person", "individual_zlhk", footer_label_cn="诉讼调查结果确认函",
    ),
    "individual_general": DocumentRule(
        "individual_general", "个人通用签字页", "General Purpose Signing Pages Individual",
        "issuer", 5, "person", "individual_general_variants",
    ),
    "individual_connected": DocumentRule(
        "individual_connected", "关连人士问卷", "Connected Persons Questionnaire",
        "issuer", 1, "person", "individual_questionnaire_cn",
    ),
    "individual_competing": DocumentRule(
        "individual_competing", "同业竞争问卷", "Competing Business Questionnaire",
        "issuer", 1, "person", "individual_questionnaire_cn",
    ),
    "jcs_litigation": DocumentRule(
        "jcs_litigation", "背景及诉讼查册确认函", "Confirmations regarding background and litigation search results",
        "sponsor", 1, "person", "individual_zlhk", footer_label_cn="诉讼调查结果确认函",
    ),
    "jcs_general": DocumentRule(
        "jcs_general", "个人通用签字页", "General Purpose Signing Pages Individual",
        "issuer", 5, "person", "individual_general_variants",
    ),
    "former_ddq": DocumentRule(
        "former_ddq", "离任董事尽调问卷签字页", "Former director due diligence questionnaire signature page",
        "sponsor", 2, "person", "former_director_ddq",
    ),
    "former_litigation": DocumentRule(
        "former_litigation", "背景及诉讼查册确认函", "Confirmations regarding background and litigation search results",
        "sponsor", 2, "person", "individual_zlhk_no_title", footer_label_cn="诉讼调查结果确认函",
    ),
    "cs_b2b": DocumentRule(
        "cs_b2b", "控股股东之背对背确认函", "CS's A1 back-to-back confirmations",
        "sponsor", 2, "entity", "corporate_zlhk",
    ),
    "cs_litigation": DocumentRule(
        "cs_litigation", "背景及诉讼查册确认函", "Confirmations regarding background and litigation search results",
        "sponsor", 2, "entity", "corporate_zlhk", footer_label_cn="诉讼调查结果确认函",
    ),
    "cs_general": DocumentRule(
        "cs_general", "公司通用签字页", "General Purpose Signing Pages Company",
        "issuer", 3, "entity", "corporate_general_variants_one_each",
    ),
    "cs_connected": DocumentRule(
        "cs_connected", "关连人士问卷", "Connected Persons Questionnaire",
        "issuer", 1, "entity", "corporate_questionnaire_cn",
    ),
    "cs_competing": DocumentRule(
        "cs_competing", "同业竞争问卷", "Competing Business Questionnaire",
        "issuer", 1, "entity", "corporate_questionnaire_cn",
    ),
    "senior_training_confirmation_optional": DocumentRule(
        "senior_training_confirmation_optional", "高级管理人员培训确认函", "Senior management training confirmation",
        "issuer", 1, "person", "senior_training_confirmation_cn", False,
    ),
}


ROLE_DOCS: dict[str, list[str]] = {
    "issuer_representative": [
        "m103", "working_capital", "company_b2b", "company_litigation", "csrc_indemnity", "company_general", "prospectus_cover"
    ],
    "executive_director": [
        "training_attendance", "director_training_confirmation", "training_test", "director_ddq", "ed_b2b",
        "individual_litigation", "individual_general", "individual_connected", "individual_competing",
    ],
    "non_executive_director": [
        "training_attendance", "director_training_confirmation", "training_test", "director_ddq", "ned_b2b",
        "individual_litigation", "individual_general", "individual_connected", "individual_competing",
    ],
    "independent_non_executive_director": [
        "training_attendance", "director_training_confirmation", "training_test", "director_ddq", "ined_b2b",
        "individual_litigation", "individual_connected", "individual_general",
    ],
    "senior_management": [
        "senior_ddq", "senior_b2b", "individual_litigation", "individual_connected", "individual_general",
    ],
    "joint_company_secretary": ["jcs_litigation", "jcs_general"],
    "controlling_shareholder_representative": ["cs_b2b", "cs_litigation", "cs_general", "cs_connected", "cs_competing"],
    "former_director": ["former_ddq", "former_litigation"],
}


ROLE_LABELS_CN = {
    "issuer_representative": "代表公司",
    "executive_director": "作为执行董事",
    "non_executive_director": "作为非执行董事",
    "independent_non_executive_director": "作为独立非执行董事",
    "senior_management": "作为高级管理人员",
    "joint_company_secretary": "作为联席公司秘书",
    "controlling_shareholder_representative": "作为控股股东代表",
    "former_director": "作为离任董事",
}


ROLE_LABELS_EN = {
    "issuer_representative": "For and on behalf of the issuer",
    "executive_director": "As Executive Director",
    "non_executive_director": "As Non-executive Director",
    "independent_non_executive_director": "As Independent Non-executive Director",
    "senior_management": "As Senior Management",
    "joint_company_secretary": "As Joint Company Secretary",
    "controlling_shareholder_representative": "As representative of a controlling shareholder",
    "former_director": "As Former Director",
}


DIRECTOR_ROLES = {
    "executive_director",
    "non_executive_director",
    "independent_non_executive_director",
}


def _apply_override(project: ProjectData, rule: DocumentRule) -> Optional[DocumentRule]:
    for ov in project.rule_overrides:
        if ov.document_key == rule.key:
            if ov.enabled is False:
                return None
            updated = rule
            if ov.responsible_side:
                updated = replace(updated, responsible_side=ov.responsible_side)
            if ov.copies is not None:
                updated = replace(updated, copies=max(1, ov.copies))
            return updated
    return rule


def _is_director(person: Person) -> bool:
    return any(c.role in DIRECTOR_ROLES for c in person.capacities)


def _is_senior_management(person: Person) -> bool:
    return any(c.role == "senior_management" for c in person.capacities)


def effective_capacities(person: Person) -> list[tuple[int, Capacity]]:
    """Return output capacities while preserving all raw person data.

    A director's signing requirements supersede the senior-management capacity.
    Other multi-capacity combinations remain separate and in input order.
    """
    director_present = _is_director(person)
    return [
        (index, capacity)
        for index, capacity in enumerate(person.capacities)
        if not (director_present and capacity.role == "senior_management")
    ]


def alpha_label(index: int) -> str:
    result = ""
    n = index
    while True:
        result = chr(ord("A") + n % 26) + result
        n = n // 26 - 1
        if n < 0:
            return result


def docs_for_capacity(project: ProjectData, person: Person, capacity: Capacity) -> list[DocumentRule]:
    if capacity.role == "senior_management" and _is_director(person):
        return []

    keys = list(ROLE_DOCS.get(capacity.role, []))

    if capacity.role in DIRECTOR_ROLES and _is_senior_management(person):
        # Generate one combined DDQ inside the director group, instead of a
        # second senior-management group and duplicate signing pages.
        keys = ["director_senior_ddq" if k == "director_ddq" else k for k in keys]

    if capacity.role == "senior_management" and project.options.include_senior_management_training:
        keys = ["training_attendance", "training_test"] + keys
        if project.options.include_optional_senior_management_training_confirmation:
            keys.insert(1, "senior_training_confirmation_optional")

    out: list[DocumentRule] = []
    for key in keys:
        rule = _apply_override(project, RULES[key])
        if rule:
            out.append(rule)
    return out


def checklist_items(project: ProjectData) -> list[ChecklistItem]:
    entity_map = {e.id: e for e in project.entities}
    items: list[ChecklistItem] = []
    for person_index, person in enumerate(project.people):
        person_label = alpha_label(person_index)
        item_number = 0
        for capacity_index, capacity in effective_capacities(person):
            entity = None
            if capacity.role == "issuer_representative":
                entity = entity_map.get(project.issuer_entity_id)
            elif capacity.role == "controlling_shareholder_representative":
                entity = entity_map.get(capacity.represented_entity_id or "")

            for document_index, rule in enumerate(docs_for_capacity(project, person, capacity)):
                item_number += 1
                items.append(ChecklistItem(
                    person_index=person_index,
                    capacity_index=capacity_index,
                    document_index=document_index,
                    person_label=person_label,
                    item_number=item_number,
                    reference=f"{person_label}{item_number}",
                    person=person,
                    capacity=capacity,
                    entity=entity,
                    rule=rule,
                ))
    return items


def preview_rows(project: ProjectData) -> list[dict]:
    rows: list[dict] = []
    for item in checklist_items(project):
        person = item.person
        capacity = item.capacity
        entity = item.entity
        rule = item.rule
        rows.append({
            "person_index": item.person_index,
            "capacity_index": item.capacity_index,
            "document_index": item.document_index,
            "checklist_ref": item.reference,
            "person_id": person.id,
            "person_name_en": person.name_en,
            "person_name_cn": person.name_cn,
            "role": capacity.role,
            "role_label_cn": ROLE_LABELS_CN[capacity.role],
            "role_label_en": ROLE_LABELS_EN[capacity.role],
            "entity_id": entity.id if entity else None,
            "entity_name_en": entity.name_en if entity else "",
            "entity_name_cn": entity.name_cn if entity else "",
            "document_key": rule.key,
            "document_name_cn": rule.name_cn,
            "document_name_en": rule.name_en,
            "responsible_side": rule.responsible_side,
            "copies": rule.copies,
            "scope": rule.scope,
            "template_family": rule.template_family,
            "note_cn": rule.note_cn,
        })
    return rows
