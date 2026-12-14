from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.database.db import Base


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    project_title = Column(String(200), nullable=False)
    client_request = Column(Text, nullable=False)
    project_brief = Column(Text, nullable=False)
    deliverables = Column(Text, nullable=False)
    analysis_result = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
