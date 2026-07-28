import json
from app.schemas import QuestionSubmission, QuestionGradingResult
from app.omniroute_client import call_omniroute


async def grade_graph(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades graph structure and network diagram submissions."""
    student_graph = (
        json.dumps(q.student_graph_data, indent=2)
        if isinstance(q.student_graph_data, dict)
        else str(q.student_graph_data or "No graph provided")
    )
    expected_graph = (
        json.dumps(q.expected_graph_data, indent=2)
        if isinstance(q.expected_graph_data, dict)
        else str(q.expected_graph_data or "Not specified")
    )

    prompt = f"""
    GRAPH QUESTION: {q.question_text}
    EXPECTED GRAPH STRUCTURE / ADJACENCY:
    {expected_graph}
    STUDENT GRAPH STRUCTURE:
    {student_graph}
    RUBRIC / GUIDELINES: {q.rubric_guidelines or 'Check nodes, edges, connections, and graph properties.'}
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
