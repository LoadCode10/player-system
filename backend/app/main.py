from fastapi import FastAPI,Request, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import SkillNotFound, SkillAlreadyExists, InvalidSkillReferenceError, QuestNotFoundError
from app.core.exception_handlers import register_exception_handlers

from app.models.quest import Quest, QuestStep, quest_skill
from app.schemas.quest_schema import QuestCreate,QuestRead,QuestSummary, QuestUpdate
from app.db.session import get_db
from app.models.skill import Skill
from app.routers import skills
from app.models.enums import QuestStatus, Rank


app = FastAPI(title="The System API")


register_exception_handlers(app)

app.include_router(skills.router)

@app.get("/quests/{quest_id}", response_model=QuestRead, status_code=status.HTTP_200_OK)
def get_quest(
    quest_id : str,
    db:Session = Depends(get_db)
):
    founded_quest = db.query(Quest).filter_by(
        id_quest = quest_id
    ).first()

    if founded_quest is None:
        raise QuestNotFoundError(id_quest=quest_id)
    return founded_quest


@app.get("/quests", response_model=list[QuestSummary], status_code=status.HTTP_200_OK)
def list_quests(
    db: Session = Depends(get_db)
):
    quests = db.scalars(
        select(Quest)
        .options(selectinload(Quest.skills))
        .order_by(Quest.created_at.desc())
    ).all()

    return quests
    


    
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


