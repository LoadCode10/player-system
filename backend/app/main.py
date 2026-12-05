from datetime import datetime, timezone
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
from app.routers import skills, quests
from app.models.enums import QuestStatus, Rank


app = FastAPI(title="The System API")


register_exception_handlers(app)

app.include_router(skills.router)
app.include_router(quests.router)



