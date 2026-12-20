from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.models.enums import QuestStatus, Rank

from app.schemas.quest_schema import QuestCreate,QuestRead,QuestSummary,QuestUpdate, StepRead, StepUpdate

from app.services.quest_service import list_quests, get_quest,create_quest, update_quest, start_quest, clear_quest, toggle_step, delete_quest

router = APIRouter(tags=["Quests"])

@router.get("/quests/{quest_id}", response_model=QuestRead, status_code=status.HTTP_200_OK)
def get_quest_byID_endpoint(
  quest_id : str,
  db:Session = Depends(get_db)
):
  return get_quest(quest_id=quest_id, db=db)


# @router.get("/quests", response_model=list[QuestSummary], status_code=status.HTTP_200_OK)
# def get_quests_list_endpoint(db: Session=Depends(get_db)):
#   return list_quests(db=db)

@router.get("/quests",response_model=list[QuestSummary], status_code=status.HTTP_200_OK)
def list_quests_endpoint(
    status: QuestStatus | None = None,
    rank: Rank | None = None,
    skill_id: str | None = None,
    topic: str | None = None,
    db: Session = Depends(get_db),
):
  return list_quests(db=db, status=status,  rank=rank, skill_id=skill_id, topic=topic)


@router.post("/quests", response_model=QuestRead, status_code=status.HTTP_201_CREATED)
def create_quest_endpoint(
    quest_data : QuestCreate,
    db: Session= Depends(get_db)
):
  return create_quest(quest_data=quest_data, db=db)


@router.patch("/quests/{quest_id}", response_model=QuestRead, status_code=status.HTTP_200_OK)
def update_quest_endpoint(
  new_data : QuestUpdate,
  quest_id : str,
  db: Session=Depends(get_db)
):
  return update_quest(new_data=new_data, quest_id=quest_id, db=db)


@router.post("/quests/{quest_id}/start", response_model=QuestRead, status_code=status.HTTP_200_OK)
def start_quest_endpoint(
    quest_id :str,
    db: Session = Depends(get_db)
):
  return start_quest(quest_id=quest_id, db=db)


@router.post("/quests/{quest_id}/clear", response_model=QuestRead,status_code=status.HTTP_200_OK)
def clear_quest_endpoint(
    quest_id :str,
    db: Session = Depends(get_db)
):
  return clear_quest(quest_id=quest_id, db=db)

@router.patch("/quests/{quest_id}/steps/{id_step}", response_model=StepRead, status_code=status.HTTP_200_OK)
def toggle_step_endpoint(
  quest_id:str,
  id_step:str,
  step_data: StepUpdate,
  db:Session = Depends(get_db)
):
  return toggle_step(quest_id=quest_id, id_step=id_step, step_data=step_data, db=db)


@router.delete("/quests/{quest_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quest_endpoint(quest_id: str, db: Session = Depends(get_db)):
    delete_quest(quest_id=quest_id, db=db)