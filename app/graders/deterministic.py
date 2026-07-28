from app.schemas import QuestionSubmission, QuestionGradingResult


def grade_mcq(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades single-choice MCQ question deterministically."""
    selected = set(q.student_selected_options or [])
    correct = set(q.correct_options or [])

    is_correct = (selected == correct) and len(selected) > 0
    obtained_marks = q.max_marks if is_correct else 0.0
    
    correct_str = ", ".join(correct) if correct else "None specified"
    feedback = "Correct answer." if is_correct else f"Incorrect. Correct option: {correct_str}"

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=obtained_marks,
        max_marks=q.max_marks,
        feedback=feedback,
        is_correct=is_correct
    )


def grade_msq(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades multiple-select MSQ question with partial credit calculation."""
    selected = set(q.student_selected_options or [])
    correct = set(q.correct_options or [])

    if not selected:
        return QuestionGradingResult(
            question_id=q.question_id,
            question_type=q.question_type,
            obtained_marks=0.0,
            max_marks=q.max_marks,
            feedback="No options selected.",
            is_correct=False
        )

    # Any incorrect option selected -> 0 marks
    if not selected.issubset(correct):
        correct_str = ", ".join(correct)
        return QuestionGradingResult(
            question_id=q.question_id,
            question_type=q.question_type,
            obtained_marks=0.0,
            max_marks=q.max_marks,
            feedback=f"Incorrect selection. Correct options: {correct_str}",
            is_correct=False
        )

    # Calculate partial credit proportionally
    fraction = len(selected) / len(correct)
    obtained = round(q.max_marks * fraction, 2)
    is_full = (obtained == q.max_marks)

    feedback = "Full credit awarded." if is_full else f"Partial credit ({len(selected)}/{len(correct)} correct selections)."

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=obtained,
        max_marks=q.max_marks,
        feedback=feedback,
        is_correct=is_full
    )


def grade_fill_blanks(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades Fill-in-the-blanks with case-insensitive string normalization."""
    student_ans = [s.strip().lower() for s in (q.student_fill_answers or [])]
    correct_ans = [c.strip().lower() for c in (q.correct_fill_answers or [])]

    if not student_ans or len(student_ans) != len(correct_ans):
        return QuestionGradingResult(
            question_id=q.question_id,
            question_type=q.question_type,
            obtained_marks=0.0,
            max_marks=q.max_marks,
            feedback=f"Incorrect fill answers. Expected: {', '.join(correct_ans)}",
            is_correct=False
        )

    matched_count = sum(1 for s, c in zip(student_ans, correct_ans) if s == c)
    fraction = matched_count / len(correct_ans)
    obtained = round(q.max_marks * fraction, 2)
    is_full = (obtained == q.max_marks)

    feedback = f"Matched {matched_count}/{len(correct_ans)} blanks correctly."

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=obtained,
        max_marks=q.max_marks,
        feedback=feedback,
        is_correct=is_full
    )
