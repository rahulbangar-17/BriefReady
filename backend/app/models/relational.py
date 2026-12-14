from sqlalchemy import Column, BigInteger, Integer, String, Text, Boolean, DateTime, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.sql import func
from app.database.db import Base

ID_TYPE = BigInteger().with_variant(Integer, 'sqlite')


class User(Base):
    __tablename__ = "users"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ClientRequest(Base):
    __tablename__ = "client_requests"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    user_id = Column(ID_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class RequirementItem(Base):
    __tablename__ = "requirement_items"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    request_id = Column(ID_TYPE, ForeignKey("client_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_text = Column(Text, nullable=False)
    classification = Column(String(20), nullable=False)
    supporting_quote = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (
        CheckConstraint("classification IN ('confirmed','unclear','missing')"),
        CheckConstraint("classification <> 'confirmed' OR (supporting_quote IS NOT NULL AND LENGTH(TRIM(supporting_quote)) > 0)"),
    )


class Brief(Base):
    __tablename__ = "briefs"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    request_id = Column(ID_TYPE, ForeignKey("client_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, server_default="draft")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (CheckConstraint("status IN ('draft','approved')"),)


class BriefVersion(Base):
    __tablename__ = "brief_versions"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    brief_id = Column(ID_TYPE, ForeignKey("briefs.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("brief_id", "version_number"), CheckConstraint("version_number > 0"))


class ChecklistItem(Base):
    __tablename__ = "checklist_items"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    request_id = Column(ID_TYPE, ForeignKey("client_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    item_text = Column(Text, nullable=False)
    is_completed = Column(Boolean, nullable=False, server_default="false")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ClientQuestion(Base):
    __tablename__ = "client_questions"
    id = Column(ID_TYPE, primary_key=True, autoincrement=True)
    request_id = Column(ID_TYPE, ForeignKey("client_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    priority = Column(String(20), nullable=False, server_default="medium")
    is_answered = Column(Boolean, nullable=False, server_default="false")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (CheckConstraint("priority IN ('high','medium','low')"),)
