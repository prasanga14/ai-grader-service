import asyncio
import logging
from typing import List, Dict, Any, Optional
import httpx
from pydantic import BaseModel

from app.config import settings
from app.schemas import TestCaseModel

logger = logging.getLogger(__name__)

# Standard Judge0 CE Language IDs
LANGUAGE_MAP: Dict[str, int] = {
    "python": 71,
    "python3": 71,
    "py": 71,
    "javascript": 63,
    "js": 63,
    "node": 63,
    "nodejs": 63,
    "typescript": 74,
    "ts": 74,
    "c": 50,
    "cpp": 54,
    "c++": 54,
    "java": 62,
    "csharp": 51,
    "c#": 51,
    "go": 60,
    "rust": 73,
    "php": 68,
    "ruby": 72
}


class Judge0Result(BaseModel):
    test_case_index: int
    input_data: str
    expected_output: str
    actual_output: str
    status_id: int
    status_description: str
    passed: bool
    score: float
    time: Optional[str] = None
    memory: Optional[int] = None
    compile_output: Optional[str] = None
    stderr: Optional[str] = None


class Judge0ExecutionReport(BaseModel):
    is_executed: bool
    total_test_cases: int
    passed_test_cases: int
    failed_test_cases: int
    total_score: float
    max_possible_score: float
    results: List[Judge0Result]
    execution_error: Optional[str] = None


async def execute_single_test_case(
    client: httpx.AsyncClient,
    base_url: str,
    source_code: str,
    language_id: int,
    test_case: TestCaseModel,
    index: int
) -> Judge0Result:
    """Executes a single test case safely against Judge0 API."""
    url = f"{base_url.rstrip('/')}/submissions?wait=true"

    payload = {
        "source_code": source_code,
        "language_id": language_id,
        "stdin": test_case.input or "",
        "expected_output": test_case.expected_output or "",
        "cpu_time_limit": 5.0,
        "memory_limit": 128000
    }

    try:
        response = await client.post(url, json=payload, timeout=15.0)
        response.raise_for_status()
        data = response.json()

        status_id = data.get("status", {}).get("id", 0)
        status_desc = data.get("status", {}).get("description", "Unknown")
        stdout = (data.get("stdout") or "").strip()
        stderr = (data.get("stderr") or "").strip()
        compile_out = (data.get("compile_output") or "").strip()

        # Status ID 3 = "Accepted" (Passed test case)
        passed = (status_id == 3)
        earned_score = test_case.score if passed else 0.0

        actual = stdout if stdout else (compile_out or stderr or "No output")

        return Judge0Result(
            test_case_index=index,
            input_data=test_case.input or "",
            expected_output=test_case.expected_output or "",
            actual_output=actual,
            status_id=status_id,
            status_description=status_desc,
            passed=passed,
            score=earned_score,
            time=data.get("time"),
            memory=data.get("memory"),
            compile_output=compile_out,
            stderr=stderr
        )

    except Exception as e:
        logger.warning(f"Judge0 test case {index} execution error: {e}")
        return Judge0Result(
            test_case_index=index,
            input_data=test_case.input or "",
            expected_output=test_case.expected_output or "",
            actual_output=f"Execution Error: {str(e)}",
            status_id=13,
            status_description="Internal Error",
            passed=False,
            score=0.0,
            stderr=str(e)
        )


async def run_judge0_eval(
    source_code: str,
    language: str,
    test_cases: List[TestCaseModel]
) -> Judge0ExecutionReport:
    """
    Runs student code against Judge0 API across all test cases concurrently.
    """
    if not source_code or not test_cases:
        return Judge0ExecutionReport(
            is_executed=False,
            total_test_cases=0,
            passed_test_cases=0,
            failed_test_cases=0,
            total_score=0.0,
            max_possible_score=0.0,
            results=[],
            execution_error="No code or test cases provided."
        )

    lang_lower = (language or "python").lower().strip()
    lang_id = LANGUAGE_MAP.get(lang_lower, 71)

    base_url = settings.JUDGE0_URL

    async with httpx.AsyncClient() as client:
        try:
            tasks = [
                execute_single_test_case(client, base_url, source_code, lang_id, tc, idx + 1)
                for idx, tc in enumerate(test_cases)
            ]
            results: List[Judge0Result] = await asyncio.gather(*tasks)

            passed_count = sum(1 for r in results if r.passed)
            failed_count = len(results) - passed_count
            total_score = sum(r.score for r in results)
            max_score = sum(tc.score for tc in test_cases)

            return Judge0ExecutionReport(
                is_executed=True,
                total_test_cases=len(results),
                passed_test_cases=passed_count,
                failed_test_cases=failed_count,
                total_score=round(total_score, 2),
                max_possible_score=round(max_score, 2),
                results=results
            )

        except Exception as e:
            logger.error(f"Failed to connect to Judge0 API at {base_url}: {e}")
            return Judge0ExecutionReport(
                is_executed=False,
                total_test_cases=len(test_cases),
                passed_test_cases=0,
                failed_test_cases=len(test_cases),
                total_score=0.0,
                max_possible_score=sum(tc.score for tc in test_cases),
                results=[],
                execution_error=f"Judge0 connection error: {str(e)}"
            )
