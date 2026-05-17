from sqlalchemy import Column, Integer, String
from database import Base

class BalloonTask(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(String, unique=True, index=True) # Unique key: slug_segment_handle_problemId
    handle = Column(String, index=True)
    problem_name = Column(String, index=True)
    segment = Column(String, index=True, default="default")
    status = Column(String, default="pending") # pending, done
    assigned_to = Column(String, nullable=True)
