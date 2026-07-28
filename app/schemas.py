from enum import Enum
from typing import List, Optional, Union, Dict, Any
from pydantic import BaseModel, Field


class QuestionType(str, Enum):
    MCQ = "MCQ"                     # Multiple Choice (Single answer)
    MSQ = "MSQ"                     # Multiple Select (Multiple answers)
    FILL_BLANKS = "FILL_BLANKS"     # Fill in the blanks
    SHORT_ANSWER = "SHORT_ANSWER"   # Subjective text / short answer
    LATEX = "LATEX"                 # Math / LaTeX formulas
    GRAPH = "GRAPH"                 # Graph structure / diagram
    CODE_INPUT = "CODE_INPUT"       # Code snippet + output/tests
    NOTEBOOK = "NOTEBOOK"           # Jupyter notebook (.ipynb)
    PDF_ASSIGNMENT = "PDF_ASSIGNMENT"# PDF file (word/text or handwritten)


class TestCaseModel(BaseModel):
    input: Optional[str] = ""
    expected_output: Optional[str] = ""
    score: Optional[float] = 1.0


class QuestionSubmission(BaseModel):
    question_id: str
    question_type: QuestionType
    question_text: str
    max_marks: float

    # MCQ / MSQ specific fields
    student_selected_options: Optional[List[str]] = None
    correct_options: Optional[List[str]] = None

    # Fill in blanks fields
    student_fill_answers: Optional[List[str]] = None
    correct_fill_answers: Optional[List[str]] = None

    # Subjective & Code text fields
    student_answer_text: Optional[str] = None
    rubric_guidelines: Optional[str] = None
    student_code_output: Optional[str] = None

    # Code Input & Judge0 execution fields
    language: Optional[str] = "python"
    starter_code: Optional[str] = None
    test_cases: Optional[List[TestCaseModel]] = None

    # LaTeX specific fields
    expected_latex_answer: Optional[str] = None

    # Graph specific fields
    student_graph_data: Optional[Union[Dict[str, Any], str]] = None
    expected_graph_data: Optional[Union[Dict[str, Any], str]] = None

    # Notebook specific fields (raw dict content or base64/json string)
    notebook_content: Optional[Union[Dict[str, Any], str]] = None

    # PDF Assignment specific fields (URL or base64 encoded PDF string)
    pdf_url_or_base64: Optional[str] = None


class QuestionGradingResult(BaseModel):
    question_id: str
    question_type: QuestionType
    obtained_marks: float
    max_marks: float
    feedback: str
    is_correct: bool


class GradeExamRequest(BaseModel):
    submission_id: str
    exam_id: Optional[str] = None
    student_id: Optional[str] = None
    questions: List[QuestionSubmission]


class GradeExamResponse(BaseModel):
    submission_id: str
    exam_id: Optional[str] = None
    student_id: Optional[str] = None
    total_obtained_marks: float
    total_max_marks: float
    percentage: float
    results: List[QuestionGradingResult]


class LLMGradingOutputSchema(BaseModel):
    obtained_marks: float = Field(description="The score awarded to the student.")
    feedback: str = Field(description="Clear, concise feedback explaining the marks given.")
    is_correct: bool = Field(description="True if full marks or substantially correct.")
