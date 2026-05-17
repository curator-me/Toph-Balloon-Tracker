from pydantic import BaseModel
from typing import Optional

class TaskBase(BaseModel):
    submission_id: str
    handle: str
    problem_name: str
    segment: str = "default"

class TaskCreate(TaskBase):
    pass

class Task(TaskBase):
    id: int
    status: str
    assigned_to: Optional[str] = None

    class Config:
        orm_mode = True
