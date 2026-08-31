from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


RoleType = Literal[
    "issuer_representative",
    "executive_director",
    "non_executive_director",
    "independent_non_executive_director",
    "senior_management",
    "joint_company_secretary",
    "controlling_shareholder_representative",
    "former_director",
]

CounselSide = Literal["issuer", "sponsor"]


class Counsel(BaseModel):
    name: str = ""
    abbreviation: str = ""


class Entity(BaseModel):
    id: str
    name_en: str = ""
    name_cn: str = ""
    entity_type: Literal["issuer", "controlling_shareholder", "other"] = "other"


class Capacity(BaseModel):
    role: RoleType
    represented_entity_id: Optional[str] = None
    title_en_override: Optional[str] = None
    title_cn_override: Optional[str] = None


class TitleEntry(BaseModel):
    id: str
    title_en: str = ""
    title_cn: str = ""
    custom: bool = False


class Person(BaseModel):
    id: str
    name_en: str
    name_cn: str = ""
    salutation: str = ""
    title_en: str = ""
    title_cn: str = ""
    positions: list[TitleEntry] = Field(default_factory=list)
    current_status: Literal["current", "former"] = "current"
    capacities: list[Capacity] = Field(default_factory=list)
    remarks: str = ""


class ProjectOptions(BaseModel):
    include_senior_management_training: bool = False
    include_optional_senior_management_training_confirmation: bool = False
    checklist_title_en: str = "Signing Master Checklist for A1 Submission"
    checklist_title_cn: str = "提交 A1 申请签字控制表"


class RuleOverride(BaseModel):
    document_key: str
    enabled: Optional[bool] = None
    responsible_side: Optional[CounselSide] = None
    copies: Optional[int] = None


class ProjectData(BaseModel):
    id: Optional[str] = None
    project_name: str
    issuer_entity_id: str
    issuer_counsel: Counsel = Field(default_factory=Counsel)
    sponsor_counsel: Counsel = Field(default_factory=Counsel)
    represented_side: Literal["issuer", "sponsor"] = "issuer"
    entities: list[Entity] = Field(default_factory=list)
    people: list[Person] = Field(default_factory=list)
    custom_titles: list[TitleEntry] = Field(default_factory=list)
    options: ProjectOptions = Field(default_factory=ProjectOptions)
    rule_overrides: list[RuleOverride] = Field(default_factory=list)
