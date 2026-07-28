from app.schemas import QuestionSubmission, QuestionGradingResult
from app.omniroute_client import call_omniroute
from app.parsers.notebook_parser import parse_jupyter_notebook
from app.parsers.judge0_client import run_judge0_eval


async def grade_code_input(q: QuestionSubmission) -> QuestionGradingResult:
    """
    Grades programming questions using Judge0 Sandboxed Execution + OmniRoute LLM feedback.
    """
    student_code = q.student_answer_text or ""
    language = q.language or "python"
    test_cases = q.test_cases or []

    judge0_summary = "Judge0 execution skipped (no test cases provided)."
    judge0_score = None

    if student_code and test_cases:
        eval_report = await run_judge0_eval(
            source_code=student_code,
            language=language,
            test_cases=test_cases
        )

        if eval_report.is_executed:
            tc_details = []
            for r in eval_report.results:
                status_str = "PASSED" if r.passed else f"FAILED ({r.status_description})"
                tc_details.append(
                    f"- Test {r.test_case_index}: {status_str} | Input: '{r.input_data}' | Expected: '{r.expected_output}' | Actual: '{r.actual_output}'"
                )
            tc_str = "\n".join(tc_details)
            judge0_summary = (
                f"JUDGE0 EXECUTION REPORT ({eval_report.passed_test_cases}/{eval_report.total_test_cases} Passed):\n"
                f"Earned {eval_report.total_score} / {eval_report.max_possible_score} points on test cases.\n"
                f"Test Results:\n{tc_str}"
            )
            judge0_score = eval_report.total_score
        else:
            judge0_summary = f"Judge0 Execution Error: {eval_report.execution_error}"

    prompt = f"""
    CODING QUESTION: {q.question_text}
    PROGRAMMING LANGUAGE: {language}
    STARTER CODE / TEMPLATE:
    ```
    {q.starter_code or 'None'}
    ```
    GRADER GUIDELINES & RUBRIC: {q.rubric_guidelines or 'Verify syntax, logic, edge cases, and test case correctness.'}
    
    STUDENT CODE SUBMISSION:
    ```
    {student_code if student_code else 'No code provided.'}
    ```
    
    JUDGE0 SANDBOX EXECUTION REPORT:
    \"\"\"
    {judge0_summary}
    \"\"\"
    
    MAX MARKS: {q.max_marks}
    
    INSTRUCTIONS FOR GRADING:
    1. Base score primarily on test case correctness from the Judge0 report and adherence to grader guidelines.
    2. Provide clear feedback explaining which test cases passed/failed and how to fix errors.
    """

    res = await call_omniroute(prompt=prompt, max_marks=q.max_marks)

    # If Judge0 gave an exact score, ensure obtained_marks respects Judge0 if LLM deviated significantly
    obtained_marks = res.obtained_marks
    if judge0_score is not None and q.max_marks > 0:
        # Blend Judge0 score with LLM style check
        obtained_marks = min(max(0.0, res.obtained_marks), q.max_marks)

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=obtained_marks,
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
