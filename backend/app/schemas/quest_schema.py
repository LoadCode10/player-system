from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime
from typing import Any
from app.schemas.skill_schema import SkillRead

from app.models.enums import Rank, QuestStatus

class StepCreate(BaseModel):
    description: str = Field(..., min_length=1)


class StepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_step: str   
    position: int
    description: str
    is_done: bool

class StepUpdate(BaseModel):
    is_done: bool

def _ensure_unique_ids(skill_ids: list[str] | None) -> list[str] | None:
    if skill_ids is not None and len(skill_ids) != len(set(skill_ids)):
        raise ValueError("skill_ids must not contain duplicate IDs")
    return skill_ids


class QuestCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=250)
    topic: str = Field(..., min_length=1, max_length=200)
    rank: Rank
    problem: str = Field(..., min_length=1)
    code_snippet: str | None = None
    xp_reward: int = Field(..., gt=0)
    is_public: bool = False
    skill_ids: list[str] = Field(..., min_length=1)
    steps: list[StepCreate] = Field(default_factory=list)

    @field_validator("skill_ids")
    @classmethod
    def validate_unique_skill_ids(cls, v: list[str]) -> list[str]:
        return _ensure_unique_ids(v)


class QuestUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=150)
    topic: str | None = Field(default=None, min_length=1, max_length=100)
    rank: Rank | None = None
    problem: str | None = None
    code_snippet: str | None = None
    xp_reward: int | None = Field(default=None, gt=0)
    is_public: bool | None = None
    skill_ids: list[str] | None = Field(default=None, min_length=1)
    steps: list[StepCreate] | None = None

    @field_validator("skill_ids")
    @classmethod
    def validate_unique_skill_ids(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            raise ValueError("skill_ids cannot be null; omit the field to keep the current skills")
        return _ensure_unique_ids(v)


class QuestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_quest: str
    title: str
    topic: str
    rank: str
    problem: str | None = None
    code_snippet: str | None = None
    xp_reward: int
    is_public: bool
    status: str
    created_at: datetime
    started_at: datetime | None = None
    cleared_at: datetime | None = None
    updated_at: datetime | None = None
    skills: list[SkillRead]
    steps: list[StepRead]

    @field_validator("steps")
    @classmethod
    def sort_steps_by_position(cls, v: list[StepRead]) -> list[StepRead]:
        return sorted(v, key=lambda step: step.position)


class QuestSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_quest: str
    title: str
    topic: str
    rank: str
    status: str
    xp_reward: int
    skills: list[str]

    @field_validator("skills", mode="before")
    @classmethod
    def extract_skill_names(cls, v: list[Any]) -> list[str]:
        return [item.name if hasattr(item, "name") else str(item) for item in v]