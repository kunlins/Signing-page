from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from longboard_schemas import LongBoardDocument, LongBoardProject, LongBoardSubject


ROLE_LABELS = {
    "issuer": "发行人",
    "executive_director": "执行董事",
    "non_executive_director": "非执行董事",
    "independent_non_executive_director": "独立非执行董事",
    "chief_executive_officer": "首席执行官",
    "chief_financial_officer": "首席财务官",
    "senior_management": "高级管理人员",
    "company_secretary": "公司秘书",
    "controlling_shareholder": "控股股东",
}

PARTY_LABELS = {
    "issuer_counsel": "公司律师",
    "sponsor_counsel": "保荐人律师",
    "auditor": "审计师",
    "overseas_counsel": "公司境外律师",
    "share_registrar": "股份登记处",
    "receiving_bank": "收款银行",
    "company": "公司",
    "other": "其他",
}

SCOPE_LABELS = {
    "issuer": "发行人",
    "directors": "全体董事",
    "executive_directors": "执行董事",
    "non_executive_directors": "非执行董事",
    "independent_non_executive_directors": "独立非执行董事",
    "chief_executive_officer": "首席执行官",
    "chief_financial_officer": "首席财务官",
    "senior_management": "高级管理人员",
    "company_secretaries": "公司秘书",
    "controlling_shareholders": "控股股东",
    "all_individuals": "全部个人",
    "selected": "指定主体/人员",
}


def _doc(
    key: str,
    number: str,
    section: str,
    cn: str,
    en: str,
    copies: int,
    party: str,
    scope: str,
    family: str,
    purpose: str = "",
    generate: bool = True,
    note: str = "",
    enabled: bool = True,
) -> dict:
    return {
        "id": key,
        "number": number,
        "section": section,
        "name_cn": cn,
        "name_en": en,
        "summary": "",
        "copies": copies,
        "purpose": purpose or cn,
        "responsible_party": party,
        "scope": scope,
        "enabled": enabled,
        "generate_document": generate,
        "template_family": family if generate else "none",
        "note": note,
    }


# The user-facing workflow uses one combined long-board catalogue. The two
# supplied precedents are evidence for document type, copy count and ownership;
# they are not project presets. Y-Power provides the clearest ownership column,
# while Skyline confirms the same split by highlighting sponsor-counsel items.
DEFAULT_DOCUMENTS = [
    _doc("ess_acceptance", "1", "A. 公司", "ESS条款及条件接收函", "Acceptance of ESS terms and conditions", 1, "issuer_counsel", "issuer", "none", "递交联交所", generate=False),
    _doc("verification_company", "2", "A. 公司", "验证笔记签字页", "Verification notes signature pages", 8, "sponsor_counsel", "issuer", "corporate_general", "承销协议CP文件"),
    _doc("lr1008", "3", "A. 公司", "第10.08条承诺函", "Listing Rule 10.08 undertaking", 2, "issuer_counsel", "issuer", "none", "递交联交所", generate=False),
    _doc("ccass_application", "4", "A. 公司", "中央结算及交收申请", "CCASS admission application", 1, "share_registrar", "issuer", "none", "H股证券登记处存档", generate=False, note="通常单独签署，份数待项目确认。"),
    _doc("h_share_sample", "5", "A. 公司", "H股股票样本", "H share certificate sample", 1, "share_registrar", "issuer", "none", "递交HKSCC", generate=False, note="待股份登记处提供。"),
    _doc("share_signature_specimen", "6", "A. 公司", "股份证书签字样本", "Share certificate signature specimen", 1, "share_registrar", "issuer", "none", "用于公司股票证书", generate=False, note="份数待股份登记处确认。"),
    _doc("director_service_company", "8", "A. 公司", "董事服务协议（公司签署页）", "Directors' service agreements - company signature", 25, "issuer_counsel", "issuer", "none", "合同存档", generate=False),
    _doc("continuing_connected_transactions", "9", "A. 公司", "持续关连交易框架协议", "Continuing connected transaction framework agreements", 12, "issuer_counsel", "issuer", "none", "合同存档", generate=False, note="项目如适用才启用。", enabled=False),
    _doc("securities_seal", "10", "A. 公司", "证券印章印记", "Securities seal specimen", 1, "share_registrar", "issuer", "none", "H股证券登记处存档", generate=False, note="份数待股份登记处确认。"),
    _doc("share_registrar_agreement", "11", "A. 公司", "H股证券登记处协议书", "H share registrar agreement", 2, "share_registrar", "issuer", "none", "存档执行", generate=False),
    _doc("predeposit_form", "12", "A. 公司", "股份预存表", "Pre-deposit form for H share full circulation", 2, "share_registrar", "issuer", "none", "H股全流通程序文件", generate=False, enabled=False),
    _doc("full_circulation_undertaking", "13", "A. 公司", "H股全流通承诺书", "Undertaking letter for H share full circulation", 2, "share_registrar", "issuer", "none", "H股全流通程序文件", generate=False, enabled=False),
    _doc("temporary_h_share_register", "14", "A. 公司", "临时H股股东名册", "Temporary H share register", 2, "share_registrar", "issuer", "none", "H股全流通程序文件", generate=False, enabled=False),
    _doc("registrar_instruction", "15", "A. 公司", "H股证券登记处指示信函", "Instruction letter to H share registrar", 2, "share_registrar", "issuer", "none", "H股全流通程序文件", generate=False, enabled=False),
    _doc("standard_transfer_form_notice", "16", "A. 公司", "采纳标准转让表格的通知", "Notice of adoption of standard transfer form", 1, "issuer_counsel", "issuer", "none", "递交联交所", generate=False),
    _doc("chats_authorisation", "17", "A. 公司", "CHATS直接扣账及资料披露授权函", "CHATS debit and disclosure authorisation", 2, "share_registrar", "issuer", "none", "H股证券登记处存档", generate=False),
    _doc("accountants_report_lor", "18", "A. 公司", "会计师报告陈述函", "LOR - Accountants' report", 3, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("underlying_fs_auditor_report", "19", "A. 公司", "基础财务报表审计报告", "Auditor's report for underlying financial statements", 1, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("appendix_ii_lor", "20", "A. 公司", "附录二未经审计备考财务资料陈述函", "LOR - Appendix II unaudited pro forma financial information", 3, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("interim_review_lor", "21", "A. 公司", "中期审阅报告陈述函", "LOR - Interim review", 1, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("indebtedness_lor", "22", "A. 公司", "债项安慰函陈述函", "LOR - Indebtedness comfort letter", 3, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("working_capital_lor", "23", "A. 公司", "营运资金安慰函陈述函", "LOR - Working capital comfort letter", 2, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("comfort_letter_lor", "24", "A. 公司", "安慰函陈述函", "LOR - Comfort letter", 2, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("accountants_report_statements", "25", "A. 公司", "会计师报告相关财务报表", "Statements - Accountants' report", 2, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("underlying_fs_statements", "26", "A. 公司", "基础财务报表", "Statements - Underlying financial statements", 2, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("interim_review_statements", "27", "A. 公司", "中期审阅相关财务报表", "Statements - Interim review", 2, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("hk_arrangement_letter", "28", "A. 公司", "香港公开发售安排函", "Hong Kong public offering arrangement letter", 5, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("international_arrangement_letter", "29", "A. 公司", "国际发售安排函", "International offering arrangement letter", 5, "auditor", "issuer", "none", "提供给审计师", generate=False),
    _doc("hkua_company", "30", "A. 公司", "香港包销协议签字页", "Hong Kong Underwriting Agreement signature pages", 14, "sponsor_counsel", "issuer", "corporate_hkua", "合同存档及招股书注册"),
    _doc("iua_company", "31", "A. 公司", "国际包销协议签字页", "International Underwriting Agreement signature pages", 14, "sponsor_counsel", "issuer", "corporate_iua", "存档执行"),
    _doc("oao_exercise", "32", "A. 公司", "超额配股权行使通知签字页", "Over-allotment option exercise notice", 6, "sponsor_counsel", "issuer", "corporate_general", "存档执行"),
    _doc("bank_details", "33", "A. 公司", "银行账户资料确认函签字页", "Bank account details confirmation", 6, "sponsor_counsel", "issuer", "corporate_general", "交割文件"),
    _doc("payment_international", "34", "A. 公司", "国际发售付款指示签字页", "Payment instructions for the International Offering", 6, "sponsor_counsel", "issuer", "corporate_general", "交割文件"),
    _doc("cross_receipt_international", "35", "A. 公司", "国际发售交叉收据签字页", "Cross receipt for the International Offering", 6, "sponsor_counsel", "issuer", "corporate_general", "交割文件"),
    _doc("payment_oao", "36", "A. 公司", "超额配股权付款指示签字页", "Payment instructions for the over-allotment option", 6, "sponsor_counsel", "issuer", "corporate_general", "交割文件"),
    _doc("cross_receipt_oao", "37", "A. 公司", "超额配股权交叉收据签字页", "Cross receipt for the over-allotment option", 6, "sponsor_counsel", "issuer", "corporate_general", "交割文件"),
    _doc("profit_forecast", "38", "A. 公司", "盈利及现金流预测备忘录签字页", "Profit and cash flow forecast memorandum", 3, "sponsor_counsel", "issuer", "profit_board", "递交联交所"),
    _doc("working_capital", "39", "A. 公司", "营运资金充足性确认函签字页", "Working capital sufficiency confirmation", 3, "sponsor_counsel", "issuer", "corporate_general", "递交联交所"),
    _doc("phip_authorisation", "40", "A. 公司", "聆讯后资料集授权书", "PHIP publication authorisation", 2, "issuer_counsel", "issuer", "none", "存档执行", generate=False),
    _doc("pricing_agreement", "41", "A. 公司", "定价协议签字页", "Pricing agreement signature pages", 8, "sponsor_counsel", "issuer", "pricing_acceptance", "存档执行"),
    _doc("receiving_bank_agreement", "42", "A. 公司", "收款银行协议签字页", "Receiving bank agreement signature pages", 10, "sponsor_counsel", "issuer", "corporate_general", "存档执行"),
    _doc("rba_specimen", "43", "A. 公司", "收款银行协议签名式样", "Specimen signatures for the receiving bank agreement", 10, "sponsor_counsel", "issuer", "specimen_signatures", "存档执行"),
    _doc("prospectus_cover_confirmation", "44", "A. 公司", "招股书封面及封面确认函", "Prospectus cover and cover confirmation", 1, "issuer_counsel", "issuer", "none", "递交联交所", generate=False),
    _doc("cornerstone_agreements", "45", "A. 公司", "基石投资协议签字页", "Cornerstone investment agreement signature pages", 30, "issuer_counsel", "issuer", "none", "合同存档及招股书注册", generate=False, note="份数须按基石投资者数量调整。", enabled=False),
    _doc("fini_agreement", "46", "A. 公司", "FINI协议签字页", "FINI agreement signature pages", 2, "issuer_counsel", "issuer", "none", "递交HKSCC", generate=False),
    _doc("stock_code_application", "47", "A. 公司", "股份代号申请书／股份简称申请", "Stock code and stock short name applications", 1, "issuer_counsel", "issuer", "none", "递交联交所", generate=False),
    _doc("cmi_appointment", "48", "A. 公司", "资本市场中介机构委任函", "Capital market intermediary appointment letters", 2, "issuer_counsel", "issuer", "none", "合同存档", generate=False, note="份数须按中介机构数量调整。", enabled=False),
    _doc("general_company", "49", "A. 公司", "公司一般签字页", "General company signature pages", 30, "issuer_counsel", "issuer", "corporate_general", "留存备用"),
]


def _director_documents(prefix: str, section: str, scope: str, *, exhibit_a: bool = False) -> list[dict]:
    rows = [
        _doc(f"{prefix}_board_resolution", "1", section, "长董事会决议签字页及会议签到册", "Long board resolutions and attendance record", 2, "issuer_counsel", scope, "none", "递交联交所及承销协议CP文件", generate=False),
        _doc(f"{prefix}_verification", "2", section, "验证笔记签字页", "Verification notes signature pages", 8, "sponsor_counsel", scope, "individual_signature", "承销协议CP文件"),
        _doc(f"{prefix}_responsibility", "3", section, "董事责任声明函签字页", "Director responsibility statement", 2, "issuer_counsel", scope, "none", "公司及保荐人存档及承销协议CP文件", generate=False),
        _doc(f"{prefix}_interests", "4", section, "董事权益声明签字页", "Director interests declaration", 2, "issuer_counsel", scope, "none", "公司及保荐人存档", generate=False),
        _doc(f"{prefix}_poa", "5", section, "董事授权书签字页", "Director power of attorney", 5, "issuer_counsel", scope, "none", "招股书注册及承销协议CP文件", generate=False),
        _doc(f"{prefix}_service", "6", section, "董事服务协议／委任函签字页", "Director service agreement or appointment letter", 2, "issuer_counsel", scope, "none", "合同存档", generate=False),
    ]
    if exhibit_a:
        rows.extend([
            _doc(f"{prefix}_form_f", "7", section, "F表格签字页", "Form F signature page", 1, "issuer_counsel", scope, "none", "递交联交所", generate=False),
            _doc("ceo_certificate", "8", section, "首席执行官证明书（附件A）", "Chief Executive Officer certificate (Exhibit A)", 8, "sponsor_counsel", "chief_executive_officer", "certificate", "承销协议CP文件"),
            _doc(f"{prefix}_general", "9", section, "一般签字页", "General signature pages", 10, "issuer_counsel", scope, "individual_signature", "留存备用"),
        ])
    else:
        rows.append(_doc(f"{prefix}_general", "7", section, "一般签字页", "General signature pages", 10, "issuer_counsel", scope, "individual_signature", "留存备用"))
    return rows


DEFAULT_DOCUMENTS.extend(_director_documents("ed", "B. 执行董事", "executive_directors", exhibit_a=True))
DEFAULT_DOCUMENTS.extend(_director_documents("ned", "C. 非执行董事", "non_executive_directors"))
DEFAULT_DOCUMENTS.extend(_director_documents("ined", "D. 独立非执行董事", "independent_non_executive_directors"))
DEFAULT_DOCUMENTS.extend([
    _doc("senior_management_general", "1", "E. 高级管理人员", "一般签字页", "General signature pages", 5, "issuer_counsel", "senior_management", "individual_signature", "留存备用"),
    _doc("cfo_certificate", "2", "E. 高级管理人员", "首席财务官证明书（附件C）", "Chief Financial Officer certificate (Exhibit C)", 8, "sponsor_counsel", "chief_financial_officer", "certificate", "承销协议CP文件"),
    _doc("company_secretary_certificate", "1", "F. 公司秘书", "公司秘书证明书（附件D）", "Company secretary certificate (Exhibit D)", 8, "sponsor_counsel", "company_secretaries", "certificate", "承销协议CP文件"),
    _doc("company_secretary_general", "2", "F. 公司秘书", "一般签字页", "General signature pages", 5, "issuer_counsel", "company_secretaries", "individual_signature", "留存备用"),
    _doc("company_secretary_poa", "3", "F. 公司秘书", "公司秘书授权书签字页", "Company secretary power of attorney", 5, "issuer_counsel", "company_secretaries", "none", "招股书注册及承销协议CP文件", generate=False),
    _doc("company_secretary_form_f", "4", "F. 公司秘书", "F表格签字页", "Form F signature page", 1, "issuer_counsel", "company_secretaries", "none", "递交联交所", generate=False),
    _doc("controlling_lr1007", "1", "G. 控股股东", "第10.07条确认函签字页", "Listing Rule 10.07 confirmation", 2, "issuer_counsel", "controlling_shareholders", "none", "递交联交所", generate=False),
    _doc("controlling_exhibit_b", "2", "G. 控股股东", "控股股东证明书（附件B）", "Controlling shareholder certificate (Exhibit B)", 8, "sponsor_counsel", "controlling_shareholders", "certificate", "承销协议CP文件"),
    _doc("controlling_hkua", "3", "G. 控股股东", "控股股东香港包销协议签字页", "Controlling shareholder HKUA signature pages", 14, "sponsor_counsel", "controlling_shareholders", "corporate_hkua", "合同存档及招股书注册"),
    _doc("controlling_iua", "4", "G. 控股股东", "控股股东国际包销协议签字页", "Controlling shareholder IUA signature pages", 14, "sponsor_counsel", "controlling_shareholders", "corporate_iua", "存档执行"),
    _doc("controlling_general", "5", "G. 控股股东", "一般签字页", "General signature pages", 5, "issuer_counsel", "controlling_shareholders", "corporate_general", "留存备用"),
])


def catalogue_payload() -> dict:
    return {
        "label": "长董事会所需签字文件清单",
        "description": "综合 Skyline 和 Y-Power 清单形成，覆盖公司律师、保荐人律师、审计师、股份登记处等负责的文件。",
        "documents": deepcopy(DEFAULT_DOCUMENTS),
    }


def default_documents() -> list[LongBoardDocument]:
    return [LongBoardDocument.model_validate(item) for item in deepcopy(DEFAULT_DOCUMENTS)]


def subject_matches(document: LongBoardDocument, subject: LongBoardSubject) -> bool:
    roles = set(subject.roles)
    if document.scope == "selected":
        return subject.id in document.selected_subject_ids
    if document.scope == "issuer":
        return "issuer" in roles
    if document.scope == "directors":
        return bool(roles & {"executive_director", "non_executive_director", "independent_non_executive_director"})
    if document.scope == "executive_directors":
        return "executive_director" in roles
    if document.scope == "non_executive_directors":
        return "non_executive_director" in roles
    if document.scope == "independent_non_executive_directors":
        return "independent_non_executive_director" in roles
    if document.scope in {"chief_executive_officer", "chief_financial_officer", "senior_management"}:
        return document.scope in roles
    if document.scope == "company_secretaries":
        return "company_secretary" in roles
    if document.scope == "controlling_shareholders":
        return "controlling_shareholder" in roles
    if document.scope == "all_individuals":
        return subject.subject_type == "individual"
    return False


@dataclass(frozen=True)
class LongBoardItem:
    document: LongBoardDocument
    subject: LongBoardSubject
    reference: str


def expanded_items(project: LongBoardProject, enabled_only: bool = True) -> list[LongBoardItem]:
    items: list[LongBoardItem] = []
    for index, document in enumerate(project.documents, start=1):
        if enabled_only and not document.enabled:
            continue
        reference = document.number.strip() or str(index)
        for subject in project.subjects:
            if subject_matches(document, subject):
                items.append(LongBoardItem(document=document, subject=subject, reference=reference))
    return items


def subject_label(subject: LongBoardSubject) -> str:
    return " ".join(value for value in [subject.name_en, subject.name_cn] if value).strip()


def party_display(project: LongBoardProject, party: str) -> str:
    intermediaries = project.intermediaries
    values = {
        "issuer_counsel": intermediaries.issuer_counsel_abbreviation or intermediaries.issuer_counsel,
        "sponsor_counsel": intermediaries.sponsor_counsel_abbreviation or intermediaries.sponsor_counsel,
        "auditor": intermediaries.auditor,
        "overseas_counsel": intermediaries.overseas_counsel,
        "share_registrar": intermediaries.share_registrar,
        "receiving_bank": intermediaries.receiving_bank,
        "company": "公司",
        "other": intermediaries.other,
    }
    return values.get(party) or PARTY_LABELS.get(party, party)


def preview_rows(project: LongBoardProject) -> list[dict]:
    rows = []
    for item in expanded_items(project):
        document, subject = item.document, item.subject
        rows.append({
            "reference": item.reference,
            "section": document.section,
            "document_id": document.id,
            "document_name_cn": document.name_cn,
            "document_name_en": document.name_en,
            "subject_id": subject.id,
            "subject_name": subject_label(subject),
            "copies": document.copies,
            "responsible_party": document.responsible_party,
            "responsible_party_display": party_display(project, document.responsible_party),
            "scope": document.scope,
            "scope_display": SCOPE_LABELS.get(document.scope, document.scope),
            "generate_document": document.generate_document,
            "note": document.note,
        })
    return rows
