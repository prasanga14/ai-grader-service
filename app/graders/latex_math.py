from app.schemas import QuestionSubmission, QuestionGradingResult
from app.omniroute_client import call_omniroute


async def grade_latex(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades Math / LaTeX expressions by checking mathematical equivalence."""
    prompt = f"""
    MATH / LATEX QUESTION: {q.question_text}
    EXPECTED LATEX ANSWER / FORMULA: {q.expected_latex_answer or 'Check mathematical correctness.'}
    STUDENT LATEX ANSWER: {q.student_answer_text or 'No answer provided.'}
    RUBRIC / GUIDELINES: {q.rubric_guidelines or 'Verify mathematical equivalence, simplification, and accuracy.'}
    MAX MARKS: {q.max_marks}
    """

    res = await call_omniroute(prompt=prompt, max_marks=q.max_marks)

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=res.obtained_marks,
        max_marks=q.max_marks,
        feedback=res.feedback,
        is_correct=res.is_correct
    )
