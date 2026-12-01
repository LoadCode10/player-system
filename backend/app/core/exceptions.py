class SkillNotFound(Exception):
  def __init__(self, skill_id: str):
    self.skill_id = skill_id
    self.message = f"Skill with id '{skill_id}' was not found."
    super().__init__(self.message)

class SkillAlreadyExists(Exception):
  def __init__(self, name: str):
    self.name = name
    self.message = f"Skill with name '{name}' already exists."
    super().__init__(self.message)

class QuestNotFoundError(Exception):
  def __init__(self, id_quest: str):
    self.id_quest = id_quest
    self.message = f"Quest with id '{id_quest}' was not found."
    super().__init__(self.message)

class InvalidSkillReferenceError(Exception):
  def __init__(self, missing_ids: list):
    self.missing_ids = missing_ids
    self.message = f"Unknown skill IDs: {sorted(missing_ids)}."
    super().__init__(self.message)