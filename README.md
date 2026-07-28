# Unified AI Exam & Assignment Grader Microservice

A lightweight, production-ready FastAPI microservice for automatically grading all 9 LMS question and assignment types. Connected to **OmniRoute** (`http://localhost:20128/v1`) for automatic LLM model failover, rate-limit protection, and key rotation across Gemini, Grok, and free providers.

---

## Supported Question & Assignment Types

1. **MCQ** (Multiple Choice — Single Answer): Instant deterministic set matching ($0 cost, `<1ms`).
2. **MSQ** (Multiple Select — Multiple Answers): Instant partial/full credit set matching ($0 cost, `<1ms`).
3. **FILL_BLANKS** (Fill in the blanks): Normalized string matching ($0 cost, `<1ms`).
4. **LATEX** (Math / Formulas): Equivalence verification via LLM.
5. **SHORT_ANSWER** (Subjective Questions): Evaluated against rubric/marking scheme via OmniRoute LLM.
6. **GRAPH** (Graph Diagrams): Node/edge adjacency list check & structure evaluation.
7. **CODE_INPUT** (Code Snippets & Outputs): Evaluated against requirements/expectations.
8. **NOTEBOOK** (Jupyter `.ipynb` files): Cell-by-cell code, markdown, and execution log evaluation.
9. **PDF_ASSIGNMENT** (PDF Submissions): Dual-mode parser that supports:
   - **Digital Text PDFs** (Word-to-PDF) via text extraction.
   - **Handwritten / Scanned Image PDFs** by converting pages to images and sending them to Vision LLMs via OmniRoute.

---

## Quick Start (Local Setup)

### 1. Install Dependencies
```bash
cd ai-grader-service
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Ensure `OMNIROUTE_URL` points to your OmniRoute instance (e.g., `http://localhost:20128/v1`).

### 3. Start Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Hosting on AWS EC2

### Option A: Running directly on EC2
1. SSH into your EC2 instance.
2. Clone the repository and install dependencies or run Docker.
3. Start OmniRoute on EC2:
   ```bash
   npm install -g omniroute
   omniroute
   ```
4. Update `.env` in `ai-grader-service`:
   ```env
   OMNIROUTE_URL=http://localhost:20128/v1
   ```
5. Run using `gunicorn`:
   ```bash
   gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```

### Option B: Docker on EC2
```bash
docker build -t ai-grader-service .
docker run -d -p 8000:8000 --env-file .env ai-grader-service
```

---

## API Documentation

### Single Grading Endpoint: `POST /api/v1/grade`

#### Request Payload Example:
```json
{
  "submission_id": "sub_1001",
  "exam_id": "exam_500",
  "student_id": "student_42",
  "questions": [
    {
      "question_id": "q1",
      "question_type": "MCQ",
      "question_text": "What is the primary function of an activation function?",
      "max_marks": 2.0,
      "student_selected_options": ["opt_a"],
      "correct_options": ["opt_a"]
    },
    {
      "question_id": "q2",
      "question_type": "SHORT_ANSWER",
      "question_text": "Explain gradient descent.",
      "max_marks": 5.0,
      "student_answer_text": "Gradient descent is an optimization algorithm...",
      "rubric_guidelines": "3m for definition, 2m for update rule explanation."
    },
    {
      "question_id": "q3",
      "question_type": "PDF_ASSIGNMENT",
      "question_text": "Assignment 1 Submission",
      "max_marks": 10.0,
      "pdf_url_or_base64": "https://example.com/student_assignment.pdf",
      "rubric_guidelines": "Evaluate problem 1 and problem 2 steps completely."
    }
  ]
}
```

#### Response Payload Example:
```json
{
  "submission_id": "sub_1001",
  "exam_id": "exam_500",
  "student_id": "student_42",
  "total_obtained_marks": 15.0,
  "total_max_marks": 17.0,
  "percentage": 88.24,
  "results": [
    {
      "question_id": "q1",
      "question_type": "MCQ",
      "obtained_marks": 2.0,
      "max_marks": 2.0,
      "feedback": "Correct answer.",
      "is_correct": true
    },
    {
      "question_id": "q2",
      "question_type": "SHORT_ANSWER",
      "obtained_marks": 4.5,
      "max_marks": 5.0,
      "feedback": "Good explanation of optimization. Minor detail missing on learning rate choice.",
      "is_correct": true
    },
    {
      "question_id": "q3",
      "question_type": "PDF_ASSIGNMENT",
      "obtained_marks": 8.5,
      "max_marks": 10.0,
      "feedback": "Steps for problem 1 are complete. Problem 2 final calculation has a minor arithmetic error.",
      "is_correct": true
    }
  ]
}
```
