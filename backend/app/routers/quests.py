from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db

from app.schemas.quest_schema import QuestCreate,QuestRead,QuestSummary,QuestUpdate

from app.services.quest_service import list_quests, get_quest,create_quest, start_quest, clear_quest

router = APIRouter(tags=["Quests"])

@router.get("/quests/{quest_id}", response_model=QuestRead, status_code=status.HTTP_200_OK)
def get_quest_byID_endpoint(
  quest_id : str,
  db:Session = Depends(get_db)
):
  return get_quest(quest_id=quest_id, db=db)


router.get("/quests", response_model=list[QuestSummary], status_code=status.HTTP_200_OK)
def get_quests_list_endpoint(db: Session=Depends(get_db)):
  return list_quests(db=db)


router.post("/quests", response_model=QuestRead, status_code=status.HTTP_201_CREATED)
def create_quest_endpoint(
    quest_data : QuestCreate,
    db: Session= Depends(get_db)
):
  return create_quest(quest_data=quest_data, db=db)


router.post("/quests/{quest_id}/start", response_model=QuestRead)
def start_quest_endpoint(
    quest_id :str,
    db: Session = Depends(get_db)
):
  return start_quest(quest_id=quest_id, db=db)


router.post("/quests/{quest_id}/clear", response_model=QuestRead)
def clear_quest_endpoint(
    quest_id :str,
    db: Session = Depends(get_db)
):
  return clear_quest(quest_id=quest_id, db=db)