from fastapi import FastAPI,Request, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import SkillNotFound, SkillAlreadyExists, InvalidSkillReferenceError, QuestNotFoundError

from app.models.quest import Quest, QuestStep, quest_skill
from app.schemas.quest_schema import QuestCreate,QuestRead,QuestSummary, QuestUpdate
from app.db.session import get_db
from app.models.skill import Skill
from app.routers import skills
from app.models.enums import QuestStatus, Rank


app = FastAPI(title="The System API")


@app.exception_handler(SkillNotFound)
async def skill_not_found_handler(
    request: Request,
    exc: SkillNotFound
):
    return JSONResponse(
        status_code=404,
        content={"detail": exc.message}
    )

@app.exception_handler(SkillAlreadyExists)
async def skill_already_exist_handler(
    request: Request,
    exc: SkillAlreadyExists
):
    return JSONResponse(
        status_code=409,
        content={"detail": exc.message}
    )

@app.exception_handler(InvalidSkillReferenceError)
async def unknown_skill_ids(
    request: Request,
    exc: InvalidSkillReferenceError
):
    return JSONResponse(
        status_code=409,
        content={"detail":exc.message}
    )

app.include_router(skills.router)

    
@app.post("/quests", response_model=QuestRead, status_code=status.HTTP_201_CREATED)
def create_quest(
    quest_data : QuestCreate,
    db: Session = Depends(get_db)
):
    skills = list(
        db.scalars(
            select(Skill)
            .where(Skill.id_skill.in_(quest_data.skill_ids))
        ).all()
    )

    if len(skills) != len(quest_data.skill_ids):
        found_ids = {s.id_skill for s in skills}
        missing = set(quest_data.skill_ids) - found_ids
        raise InvalidSkillReferenceError(missing_ids=missing)

    quest = Quest(
        title=quest_data.title,
        topic=quest_data.topic,
        rank=quest_data.rank,
        problem=quest_data.problem,
        code_snippet=quest_data.code_snippet,
        xp_reward=quest_data.xp_reward,
        is_public=quest_data.is_public,
        status=QuestStatus.AVAILABLE,
        skills=skills,
        steps=[
            QuestStep(position=idx, description=step.description, is_done=False)
            for idx, step in enumerate(quest_data.steps, start=1)
        ],
    )

    db.add(quest)
    db.commit()
    db.refresh(quest)

    return quest