# 🚀 Enterprise AI Exam & Assignment Auto-Grader Microservice

A high-throughput, production-ready **FastAPI** microservice engineered for automated evaluation of academic exams and assignments. It seamlessly combines **Judge0** sandboxed code execution, **OmniRoute** LLM gateway routing, and deterministic set matching to deliver 100% accurate scores and rich pedagogical feedback.

---

## 🏗️ Architecture Overview

```mermaid
flowchart TD
    A["LMS Frontend (lms-fe)"] -->|"Submit Exam"| B["NestJS Backend (lms-be)"]
    B -->|"Enqueue Job"| C["BullMQ / Redis Queue"]
    C -->|"POST /api/v1/grade"| D["AI Grader FastAPI Microservice"]

    subgraph Evaluation Pipeline
        D -->|"Deterministic Check"| E["MCQ / MSQ / Fill-Blanks"]
        D -->|"Sandboxed Execution"| F["Judge0 Code Execution Engine"]
        D -->|"LLM Prompting"| G["OmniRoute AI Gateway"]
        F -->|"Execution Report"| G
    end

    G -->|"JSON Score + AI Feedback"| B
    B -->|"Save to Postgres DB"| H["Instructor / Student UI"]
```

---

## ✨ Key Features & Capability Matrix

| Question Type | Evaluation Strategy | Latency | Cost Overhead |
|---|---|---|---|
| **MCQ** (Single Choice) | Set Matching | `< 1 ms` | `$0.00` |
| **MSQ** (Multiple Select) | Partial / Full Credit Set Match | `< 1 ms` | `$0.00` |
| **FILL_BLANKS** | Normalized String Match | `< 1 ms` | `$0.00` |
| **CODE_INPUT** (Programming) | **Judge0** Sandbox Execution + **OmniRoute** LLM Feedback | `1.5 - 3.0s` | Token-based |
| **SHORT_ANSWER** (Subjective) | Rubric & Marking Scheme Prompting via **OmniRoute** | `1.0 - 2.5s` | Token-based |
| **LATEX** (Math / Formulas) | Formula Equivalence Verification via LLM | `1.0 - 2.0s` | Token-based |
| **NOTEBOOK** (`.ipynb` files) | Cell-by-cell Markdown, Code & Output Evaluation | `2.0 - 4.0s` | Token-based |
| **PDF_ASSIGNMENT** | Text Extraction + Scanned Page Vision Analysis | `3.0 - 6.0s` | Token-based |
| **GRAPH** (Diagrams) | Adjacency List & Structural Graph Equivalence | `1.5 - 2.5s` | Token-based |

---

## ⚙️ Environment Variables Reference

Create a `.env` file in the root directory (refer to `.env.example`):

| Variable | Default Value | Description |
|---|---|---|
| `OMNIROUTE_URL` | `http://localhost:20128/v1` | Base URL of the OmniRoute LLM Gateway |
| `DEFAULT_MODEL` | `auto` | Target LLM model (`auto`, `grok-2`, `gemini-2.0-flash`) |
| `CONCURRENT_LLM_LIMIT` | `50` | Maximum simultaneous outgoing LLM requests to prevent rate-limits |
| `JUDGE0_URL` | `https://ce.judge0.com` | Judge0 Code Execution API endpoint |
| `HOST` | `0.0.0.0` | Server host binding |
| `PORT` | `8000` | Server port binding |

---

## 💻 Local Development Setup

### 1. Prerequisites
- **Python 3.10+**
- **Docker** (for running OmniRoute)

### 2. Installation
```bash
# Navigate to directory
cd ai-grader-service

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
```bash
cp .env.example .env
```

### 4. Run Development Server
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Server health check will be available at: `http://localhost:8000/health`.

---

## 🐳 Production Deployment Strategies

### Option A: Docker Containerization (Recommended)

#### 1. Build Docker Image
```bash
docker build -t ai-grader-service:latest .
```

#### 2. Run Container
```bash
docker run -d \
  --name ai-grader-service \
  --restart always \
  -p 8000:8000 \
  --env-file .env \
  ai-grader-service:latest
```

---

### Option B: Production Process Manager (Gunicorn + Uvicorn Workers)

For bare-metal EC2 instances, use `gunicorn` with async `uvicorn.workers.UvicornWorker`:

```bash
# Run with 4 worker processes
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

---

### Option C: Systemd Service Configuration (Linux / EC2)

Create `/etc/systemd/system/ai-grader.service`:

```ini
[Unit]
Description=AI Grader FastAPI Service
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/ai-grader-service
ExecStart=/home/ubuntu/ai-grader-service/venv/bin/gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ai-grader
```

---

## 📡 API Specification

### 1. Health Check
`GET /health`

**Response (`200 OK`)**:
```json
{
  "status": "healthy",
  "omniroute_url": "http://localhost:20128/v1",
  "default_model": "auto"
}
```

---

### 2. Batch Grade Endpoint
`POST /api/v1/grade`

#### Request Payload Example:
```json
{
  "submission_id": "sub_63d2bc48_60677d29",
  "exam_id": "exam_63d2bc48",
  "student_id": "student_60677d29",
  "questions": [
    {
      "question_id": "q1",
      "question_type": "MCQ",
      "question_text": "What data structure follows LIFO?",
      "max_marks": 1.0,
      "student_selected_options": ["Stack"],
      "correct_options": ["Stack"]
    },
    {
      "question_id": "q2",
      "question_type": "SHORT_ANSWER",
      "question_text": "What is an API?",
      "max_marks": 2.0,
      "student_answer_text": "An API is an interface that allows software systems to communicate.",
      "rubric_guidelines": "2m for clear definition of software communication interface."
    },
    {
      "question_id": "q3",
      "question_type": "CODE_INPUT",
      "question_text": "Write a Python program that reads n from stdin and prints its square.",
      "language": "python",
      "max_marks": 5.0,
      "student_answer_text": "import sys\nn = int(sys.stdin.read().strip())\nprint(n * n)",
      "test_cases": [
        { "input": "4", "expected_output": "16", "score": 2.5 },
        { "input": "9", "expected_output": "81", "score": 2.5 }
      ],
      "rubric_guidelines": "- Must read from stdin and output exact square."
    }
  ]
}
```

#### Response Payload Example (`200 OK`):
```json
{
  "submission_id": "sub_63d2bc48_60677d29",
  "exam_id": "exam_63d2bc48",
  "student_id": "student_60677d29",
  "total_obtained_marks": 8.0,
  "total_max_marks": 8.0,
  "percentage": 100.0,
  "results": [
    {
      "question_id": "q1",
      "question_type": "MCQ",
      "obtained_marks": 1.0,
      "max_marks": 1.0,
      "feedback": "Correct option selected.",
      "is_correct": true
    },
    {
      "question_id": "q2",
      "question_type": "SHORT_ANSWER",
      "obtained_marks": 2.0,
      "max_marks": 2.0,
      "feedback": "Accurate definition of API provided.",
      "is_correct": true
    },
    {
      "question_id": "q3",
      "question_type": "CODE_INPUT",
      "obtained_marks": 5.0,
      "max_marks": 5.0,
      "feedback": "All test cases passed (2/2). Code correctly reads input from stdin and outputs the square.",
      "is_correct": true
    }
  ]
}
```

---

## 🔒 Security & Sandboxing Considerations

- **Code Isolation**: All `CODE_INPUT` submissions are passed to **Judge0** containers with strict CPU limits (`5.0s`), memory limits (`128MB`), and network isolation.
- **Failover & Resiliency**: Requests to OmniRoute feature **5x retries with exponential backoff** and multi-provider failover (Grok $\leftrightarrow$ Gemini).
- **Concurrency Control**: Async semaphore throttling prevents rate-limiting during high-concurrency exam bursts.

---

## 📜 License
Internal Enterprise License — All rights reserved.
