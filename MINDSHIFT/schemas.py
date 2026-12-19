from pydantic import BaseModel, Field
from typing import Optional, Any, List

class EmployeeCreate(BaseModel):
    personnel_code: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    department: Optional[str] = None
    job_title: Optional[str] = None
    employment_type: Optional[str] = None
    experience_years: float = Field(default=0, ge=0, le=80)
class EmployeeResponse(EmployeeCreate):
    id: int
    is_active: bool
    model_config = {"from_attributes": True}
class AssessmentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    test_type: str
    description: Optional[str] = None
class QuestionCreate(BaseModel):
    text: str = Field(min_length=2)
    dimension: str = Field(min_length=1, max_length=100)
    question_type: str
    options: Optional[List[Any]] = None
    scoring_key: Optional[dict] = None
    min_score: int = 1
    max_score: int = 5
    reverse_scored: bool = False
    position: int = Field(default=1, ge=1)
    is_required: bool = True
    image_url: Optional[str] = None
class AnswerCreate(BaseModel):
    question_id: int
    value: Any
class SessionStart(BaseModel):
    employee_id: int
    assessment_id: int
class SubmitAnswers(BaseModel):
    answers: dict[str, Any]
