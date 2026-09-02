from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


LongBoardRole = Literal[
    "issuer",
    "executive_director",
    "non_executive_director",
    "independent_non_executive_director",
    "chief_executive_officer",
    "chief_financial_officer",
    "senior_management",
    "company_secretary",
    "controlling_shareholder",
]

ResponsibleParty = Literal[
    "issuer_counsel",
    "sponsor_counsel",
    "auditor",
    "overseas_counsel",
    "share_registrar",
    "receiving_bank",
    "company",
    "other",
]

DocumentScope = Literal[
    "issuer",
    "directors",
    "executive_directors",
    "non_executive_directors",
    "independent_non_executive_directors",
    "chief_executive_officer",
    "chief_financial_officer",
    "senior_management",
    "company_secretaries",
    "controlling_shareholders",
    "all_individuals",
    "selected",
]

TemplateFamily = Literal[
    "none",
    "corporate_general",
    "corporate_hkua",
    "corporate_iua",
    "profit_board",
    "pricing_acceptance",
    "specimen_signatures",
    "individual_signature",
    "individual_witness",
    "certificate",
]


class LongBoardIntermediaries(BaseModel):
    issuer_counsel: str = ""
    issuer_counsel_abbreviation: str = "Issuer Counsel"
    sponsor_counsel: str = "Jingtian & Gongcheng LLP"
    sponsor_counsel_abbreviation: str = "JTHK"
    auditor: str = "EY"
    overseas_counsel: str = ""
    share_registrar: str = "Computershare"
    receiving_bank: str = ""
    other: str = ""


class LongBoardSubject(BaseModel):
    id: str
    subject_type: Literal["individual", "corporate"] = "individual"
    name_en: str = ""
    name_cn: str = ""
    salutation: str = ""
    signer_name_en: str = ""
    signer_name_cn: str = ""
    title_en: str = ""
    title_cn: str = ""
    roles: list[LongBoardRole] = Field(default_factory=list)

    @field_validator("roles")
    @classmethod
    def unique_roles(cls, roles: list[LongBoardRole]) -> list[LongBoardRole]:
        return list(dict.fromkeys(roles))


class LongBoardDocument(BaseModel):
    id: str
    number: str = ""
    section: str = "公司文件"
    name_cn: str = ""
    name_en: str = ""
    summary: str = ""
    copies: int = Field(default=1, ge=1, le=100)
    purpose: str = ""
    responsible_party: ResponsibleParty = "issuer_counsel"
    scope: DocumentScope = "issuer"
    selected_subject_ids: list[str] = Field(default_factory=list)
    enabled: bool = True
    generate_document: bool = True
    template_family: TemplateFamily = "corporate_general"
    note: str = ""


class LongBoardProject(BaseModel):
    id: Optional[str] = None
    project_name: str
    intermediaries: LongBoardIntermediaries = Field(default_factory=LongBoardIntermediaries)
    subjects: list[LongBoardSubject] = Field(default_factory=list)
    documents: list[LongBoardDocument] = Field(default_factory=list)
