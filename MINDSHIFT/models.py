from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, UniqueConstraint, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True, index=True)
    personnel_code = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    department = Column(String(100))
    job_title = Column(String(100))
    employment_type = Column(String(50))
    experience_years = Column(Float, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    test_results = relationship("TestResult", back_populates="employee")
    sessions = relationship("AssessmentSession", back_populates="employee")

class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, index=True, nullable=True)
    title = Column(String(150), nullable=False)
    test_type = Column(String(50), nullable=False)
    description = Column(Text)
    version = Column(String(30), default="1.0")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    questions = relationship("Question", back_populates="assessment", cascade="all, delete-orphan", order_by="Question.position")
    results = relationship("TestResult", back_populates="assessment")
    sessions = relationship("AssessmentSession", back_populates="assessment")

class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    question_key = Column(String(80), nullable=True)
    text = Column(Text, nullable=False)
    dimension = Column(String(100), nullable=False)
    question_type = Column(String(30), nullable=False)
    options = Column(JSON, nullable=True)
    scoring_key = Column(JSON, nullable=True)
    min_score = Column(Integer, default=1)
    max_score = Column(Integer, default=5)
    reverse_scored = Column(Boolean, default=False)
    position = Column(Integer, default=1)
    image_url = Column(String(255), nullable=True)
    is_required = Column(Boolean, default=True)
    assessment = relationship("Assessment", back_populates="questions")
    answers = relationship("Answer", back_populates="question")

class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    status = Column(String(30), default="started")
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    result_id = Column(Integer, ForeignKey("test_results.id"), nullable=True)
    employee = relationship("Employee", back_populates="sessions")
    assessment = relationship("Assessment", back_populates="sessions")
    answers = relationship("Answer", back_populates="session", cascade="all, delete-orphan")

class Answer(Base):
    __tablename__ = "answers"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("assessment_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    value = Column(JSON, nullable=False)
    answered_at = Column(DateTime, default=datetime.utcnow)
    session = relationship("AssessmentSession", back_populates="answers")
    question = relationship("Question", back_populates="answers")
    __table_args__ = (UniqueConstraint("session_id", "question_id", name="unique_session_question"),)

class TestResult(Base):
    __tablename__ = "test_results"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    assessment_id = Column(Integer, ForeignKey("assessments.id"))
    raw_score = Column(Float)
    normalized_score = Column(Float)
    interpretation = Column(Text)
    result_data = Column(JSON, nullable=True)
    completed_at = Column(DateTime, default=datetime.utcnow)
    employee = relationship("Employee", back_populates="test_results")
    assessment = relationship("Assessment", back_populates="results")
