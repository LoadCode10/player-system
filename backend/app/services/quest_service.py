from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.skill import Skill
from app.models.enums import QuestStatus, Rank
from app.models.quest import Quest, QuestStep, quest_skill
from app.schemas.quest_schema import QuestCreate,QuestRead,QuestSummary, QuestUpdate, StepUpdate
from app.models.enums import QuestStatus, Rank

from app.core.exceptions import InvalidSkillReferenceError,InvalidStatusTransition, QuestNotFoundError, QuestNotEditable, QuestNotDeletable, QuestNotInProgress, StepNotFoundError


ALLOWED_TRANSITIONS: dict[QuestStatus, set[QuestStatus]] = {
    QuestStatus.AVAILABLE:   {QuestStatus.IN_PROGRESS},
    QuestStatus.IN_PROGRESS: {QuestStatus.CLEARED, QuestStatus.AVAILABLE},
    QuestStatus.CLEARED:     set(),
}

DELETABLE_STATUSES = {QuestStatus.AVAILABLE, QuestStatus.IN_PROGRESS}

def load_skills_or_raise(db: Session, skill_ids: list[str]) -> list[Skill]:
    requested = set(skill_ids)
    skills = db.scalars(select(Skill).where(Skill.id_skill.in_(requested))).all()
    missing = requested - {s.id_skill for s in skills}
    if missing:
        raise InvalidSkillReferenceError(missing_ids=missing)
    return list(skills)

def change_status(
  quest: Quest,
  new_status: QuestStatus
):
    if new_status not in ALLOWED_TRANSITIONS[quest.status]:
       raise InvalidStatusTransition(quest.status.value, new_status.value)

    now = datetime.now(timezone.utc)
    if new_status == QuestStatus.IN_PROGRESS:
       quest.started_at = now
    if new_status == QuestStatus.CLEARED:
       quest.cleared_at = now

    quest.status = new_status

def get_quest(quest_id : str, db:Session):
  founded_quest = db.query(Quest).filter_by(
      id_quest = quest_id
  ).first()

  if founded_quest is None:
      raise QuestNotFoundError(id_quest=quest_id)
  return founded_quest


# def list_quests(db: Session):
#   quests = db.scalars(
#       select(Quest)
#       .options(selectinload(Quest.skills))
#       .order_by(Quest.created_at.desc())
#   ).all()
#   return quests

def list_quests(
    db:Session,
    status: QuestStatus | None = None,
    rank : Rank | None = None,
    skill_id: str | None = None,
    topic: str | None = None
) -> list[Quest]:
    stmt = select(Quest).options(selectinload(Quest.skills))

    if status is not None:
        stmt = stmt.where(Quest.status == status)
    if rank is not None:
        stmt = stmt.where(Quest.rank == rank)
    if skill_id is not None:
        stmt = stmt.where(Quest.skills.any(Skill.id_skill == skill_id))
    if topic:
        stmt = stmt.where(Quest.topic.ilike(f"%{topic}%"))

    stmt = stmt.order_by(Quest.created_at.desc())
    return list(db.scalars(stmt).all())



def create_quest(quest_data : QuestCreate, db: Session):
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

def update_quest(new_data: QuestUpdate,quest_id:str, db:Session):
    quest = get_quest(quest_id=quest_id, db=db)

    if quest.status == QuestStatus.CLEARED:
       raise QuestNotEditable(quest_id)

    data = new_data.model_dump(exclude_unset=True)

    if "skill_ids" in data:
       quest.skills = load_skills_or_raise(db, data.pop("skill_ids"))

    if "steps" in data:
       if quest.status != QuestStatus.AVAILABLE:
          raise QuestNotEditable(quest_id,reason="steps can only be replaced before the quest starts")
       new_steps = data.pop("steps")
       quest.steps.clear()
       db.flush()
       quest.steps = [
            QuestStep(position=idx, description=step["description"], is_done=False)
            for idx, step in enumerate(new_steps, start=1)
        ]

    for key, value in data.items():
       setattr(quest, key, value)

    db.commit()
    db.refresh(quest)
    return quest

   
def start_quest(quest_id: str, db: Session):
    quest = get_quest(quest_id=quest_id,db=db)
    change_status(quest, QuestStatus.IN_PROGRESS)
    db.commit()
    db.refresh(quest)
    return quest

def clear_quest(quest_id: str, db: Session):
    quest = get_quest(quest_id=quest_id,db=db)
    change_status(quest, QuestStatus.CLEARED)
    db.commit()
    db.refresh(quest)
    return quest


def delete_quest(quest_id : str, db:Session):
   quest = get_quest(quest_id=quest_id , db=db)

   if quest.status not in DELETABLE_STATUSES:
      raise QuestNotDeletable(quest_id, quest.status.value)

   db.delete(quest)
   db.commit()

def toggle_step(quest_id:str, id_step: str, step_data:StepUpdate ,db:Session):
    quest = get_quest(quest_id=quest_id, db=db)

    if quest.status != QuestStatus.IN_PROGRESS:
        raise QuestNotInProgress(quest.status.value)

    step = db.get(QuestStep, id_step)
    if step is None or step.id_quest != quest_id:
       raise StepNotFoundError(id_step)

    step.is_done = step_data.is_done
    db.commit()
    db.refresh(step)
    return step


    

    