from app.schemas import QuestionSubmission, QuestionGradingResult
from app.omniroute_client import call_omniroute
from app.parsers.notebook_parser import parse_jupyter_notebook


async def grade_code_input(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades standard code snippets and outputs against rubric/expectations."""
    prompt = f"""
    CODING QUESTION: {q.question_text}
    RUBRIC / EXPECTATION: {q.rubric_guidelines or 'Code must be correct, handle edge cases, and match expected output.'}
    STUDENT CODE:
    ```
    {q.student_answer_text or 'No code provided.'}
    ```
    STUDENT CODE OUTPUT / LOGS:
    ```
    {q.student_code_output or 'No output logs provided.'}
    ```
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


async def grade_notebook(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades Jupyter Notebook (.ipynb) submissions by parsing cells & execution logs."""
    notebook_str = parse_jupyter_notebook(q.notebook_content or {})

    prompt = f"""
    JUPYTER NOTEBOOK ASSIGNMENT TASK: {q.question_text}
    RUBRIC / EXPECTATIONS: {q.rubric_guidelines or 'Evaluate code execution correctness, data processing, outputs, and markdown explanations.'}
    NOTEBOOK CONTENT:
    \"\"\"
    {notebook_str}
    \"\"\"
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
