import asyncio
import logging
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.schemas import (
    GradeExamRequest,
    GradeExamResponse,
    QuestionSubmission,
    QuestionGradingResult,
    QuestionType,
)
from app.graders.deterministic import grade_mcq, grade_msq, grade_fill_blanks
from app.graders.latex_math import grade_latex
from app.graders.subjective import grade_short_answer, grade_pdf_assignment
from app.graders.code_grader import grade_code_input, grade_notebook
from app.graders.graph_grader import grade_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai_grader_service")

app = FastAPI(
    title="Unified AI Exam & Assignment Grader",
    description="Microservice for auto-grading 9 LMS question types powered by OmniRoute",
    version="1.0.0",
)

# CORS setup for LMS backend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def dispatch_question_grading(q: QuestionSubmission) -> QuestionGradingResult:
    """Routes question submission to the specific question grader handler."""
    try:
        if q.question_type == QuestionType.MCQ:
            return grade_mcq(q)
        elif q.question_type == QuestionType.MSQ:
            return grade_msq(q)
        elif q.question_type == QuestionType.FILL_BLANKS:
            return grade_fill_blanks(q)
        elif q.question_type == QuestionType.SHORT_ANSWER:
            return await grade_short_answer(q)
        elif q.question_type == QuestionType.LATEX:
            return await grade_latex(q)
        elif q.question_type == QuestionType.GRAPH:
            return await grade_graph(q)
        elif q.question_type == QuestionType.CODE_INPUT:
            return await grade_code_input(q)
        elif q.question_type == QuestionType.NOTEBOOK:
            return await grade_notebook(q)
        elif q.question_type == QuestionType.PDF_ASSIGNMENT:
            return await grade_pdf_assignment(q)
        else:
            raise ValueError(f"Unsupported question type: {q.question_type}")
    except Exception as e:
        logger.error(f"Error grading question {q.question_id}: {e}")
        return QuestionGradingResult(
            question_id=q.question_id,
            question_type=q.question_type,
            obtained_marks=0.0,
            max_marks=q.max_marks,
            feedback=f"Internal grading error: {str(e)}",
            is_correct=False,
        )


@app.get("/health")
def health_check():
    """Health check endpoint for EC2 target group / load balancer."""
    return {
        "status": "healthy",
        "omniroute_url": settings.OMNIROUTE_URL,
        "default_model": settings.DEFAULT_MODEL,
    }


@app.post("/api/v1/grade", response_model=GradeExamResponse)
async def grade_exam(request: GradeExamRequest):
    """
    Single unified route to grade any exam or assignment containing a mixture of:
    MCQ, MSQ, Fill Blanks, Short Answer, LaTeX, Graph, Code Snippet, Jupyter Notebook, or PDF Assignment.
    """
    if not request.questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No questions provided in grading request.",
        )

    logger.info(
        f"Processing submission {request.submission_id} with {len(request.questions)} items..."
    )

    # Process all questions concurrently using asyncio.gather
    results: list[QuestionGradingResult] = await asyncio.gather(
        *(dispatch_question_grading(q) for q in request.questions)
    )

    # Aggregate scores
    total_obtained = sum(r.obtained_marks for r in results)
    total_max = sum(r.max_marks for r in results)
    percentage = (
        round((total_obtained / total_max * 100), 2) if total_max > 0 else 0.0
    )

    return GradeExamResponse(
        submission_id=request.submission_id,
        exam_id=request.exam_id,
        student_id=request.student_id,
        total_obtained_marks=round(total_obtained, 2),
        total_max_marks=round(total_max, 2),
        percentage=percentage,
        results=results,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
