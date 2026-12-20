class AppError(Exception):
  status_code: int = 400

  def __init__(self, message: str):
    super().__init__(message)

class SkillNotFound(AppError):
  status_code = 404

  def __init__(self, skill_id: str):
    self.skill_id = skill_id
    self.message = f"Skill with id '{skill_id}' was not found."
    super().__init__(self.message)

class SkillAlreadyExists(AppError):
  status_code = 409

  def __init__(self, name: str):
    self.name = name
    self.message = f"Skill with name '{name}' already exists."
    super().__init__(self.message)

class SkillInUse(AppError):
    status_code = 409

    def __init__(self, skill_id: str, quest_count: int):
        self.skill_id = skill_id
        self.quest_count = quest_count
        self.message = f"Skill with id '{skill_id}' is used by {quest_count} quest(s) and cannot be deleted."
        super().__init__(self.message)

class QuestNotFoundError(AppError):
  status_code = 404

  def __init__(self, id_quest: str):
    self.id_quest = id_quest
    self.message = f"Quest with id '{id_quest}' was not found."
    super().__init__(self.message)

class InvalidSkillReferenceError(AppError):
  status_code = 409

  def __init__(self, missing_ids: list):
    self.missing_ids = missing_ids
    self.message = f"Unknown skill IDs: {sorted(missing_ids)}."
    super().__init__(self.message)

class InvalidStatusTransition(AppError):
  status_code = 409

  def __init__(self, current: str, target: str):
    self.message = f"Cannot go from '{current}' to '{target}'."
    super().__init__(self.message)


class QuestNotEditable(AppError):
  status_code = 409

  def __init__(self, id_quest: str, reason: str = "a cleared quest cannot be modified"):
    self.message=f"Quest '{id_quest}' cannot be updated: {reason}."
    super().__init__(self.message)

class QuestNotDeletable(AppError):
  status_code = 409

  def __init__(self, id_quest: str, status: str):
    self.message=f"Quest '{id_quest}' cannot be deleted because its status is '{status}'."
    super().__init__(self.message)

class QuestNotInProgress(AppError):
  status_code = 409

  def __init__(self, status: str):
    self.message=f"Steps can only be changed while the quest is in progress (current status: '{status}')."
    super().__init__(self.message)

class StepNotFoundError(AppError):
  status_code = 404

  def __init__(self, id_step: str):
    self.message=f"Step with id '{id_step}' was not found in this quest."
    super().__init__(self.message)