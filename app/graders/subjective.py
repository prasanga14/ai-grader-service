from app.schemas import QuestionSubmission, QuestionGradingResult
from app.omniroute_client import call_omniroute
from app.parsers.pdf_parser import extract_pdf_content


async def grade_short_answer(q: QuestionSubmission) -> QuestionGradingResult:
    """Grades subjective text short answers against the rubric/marking scheme."""
    prompt = f"""
    SUBJECTIVE QUESTION: {q.question_text}
    MARKING SCHEME / RUBRIC: {q.rubric_guidelines or 'Evaluate key concepts, accuracy, and clarity.'}
    STUDENT ANSWER:
    \"\"\"
    {q.student_answer_text or 'No answer provided.'}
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


async def grade_pdf_assignment(q: QuestionSubmission) -> QuestionGradingResult:
    """
    Grades PDF Assignment submissions.
    Automatically handles digital text PDFs (Word-to-PDF) and handwritten image PDFs.
    """
    pdf_source = q.pdf_url_or_base64 or q.student_answer_text
    if not pdf_source:
        return QuestionGradingResult(
            question_id=q.question_id,
            question_type=q.question_type,
            obtained_marks=0.0,
            max_marks=q.max_marks,
            feedback="No PDF assignment file or URL provided.",
            is_correct=False
        )

    # Extract text and/or page images (for handwritten PDFs)
    extracted_text, page_images_b64 = await extract_pdf_content(pdf_source)

    prompt = f"""
    PDF ASSIGNMENT TASK: {q.question_text}
    MARKING SCHEME / RUBRIC: {q.rubric_guidelines or 'Grade student work thoroughly based on accuracy, complete steps, and reasoning.'}
    MAX MARKS: {q.max_marks}
    
    EXTRACTED STUDENT TEXT (IF DIGITAL):
    \"\"\"
    {extracted_text if extracted_text else "No digital text found. Evaluate attached handwritten/scanned page images."}
    \"\"\"
    """

    # Call OmniRoute (supporting multimodal vision images if handwritten)
    res = await call_omniroute(
        prompt=prompt,
        max_marks=q.max_marks,
        image_base64_list=page_images_b64 if page_images_b64 else None
    )

    return QuestionGradingResult(
        question_id=q.question_id,
        question_type=q.question_type,
        obtained_marks=res.obtained_marks,
        max_marks=q.max_marks,
        feedback=res.feedback,
        is_correct=res.is_correct
    )
