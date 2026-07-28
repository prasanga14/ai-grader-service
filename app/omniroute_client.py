import asyncio
import json
import re
import logging
from typing import Optional, List, Dict, Any, Union
import httpx

from app.config import settings
from app.schemas import LLMGradingOutputSchema

logger = logging.getLogger(__name__)

# Global semaphore to throttle concurrent LLM requests to OmniRoute
llm_semaphore = asyncio.Semaphore(settings.CONCURRENT_LLM_LIMIT)


def extract_json_str(text: str) -> str:
    """Removes markdown code fences if present."""
    text = text.strip()
    if text.startswith("```"):
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if match:
            return match.group(1).strip()
    return text


async def call_omniroute(
    prompt: str,
    max_marks: float,
    system_instruction: Optional[str] = None,
    image_base64_list: Optional[List[str]] = None
) -> LLMGradingOutputSchema:
    """
    Async client for sending grading requests to OmniRoute OpenAI-compatible endpoint.
    """
    if not system_instruction:
        system_instruction = (
            "You are an expert AI exam grader. Evaluate the student response against the rubric "
            "and maximum marks provided. Respond strictly in valid JSON format matching this schema: "
            '{"obtained_marks": float, "feedback": "string", "is_correct": boolean}.'
        )

    user_content: Union[str, List[Dict[str, Any]]] = prompt

    if image_base64_list:
        content_items = [{"type": "text", "text": prompt}]
        for img_b64 in image_base64_list:
            content_items.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}
            })
        user_content = content_items

    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": user_content}
    ]

    payload = {
        "model": settings.DEFAULT_MODEL,
        "messages": messages,
        "temperature": 0.1,
        "stream": False,
        "response_format": {"type": "json_object"}
    }

    url = f"{settings.OMNIROUTE_URL.rstrip('/')}/chat/completions"

    async with llm_semaphore:
        max_retries = 3
        last_exception = None

        async with httpx.AsyncClient(timeout=90.0) as client:
            for attempt in range(1, max_retries + 1):
                try:
                    response = await client.post(url, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    
                    raw_text = data["choices"][0]["message"]["content"]
                    if not raw_text or not raw_text.strip():
                        raise ValueError("Empty response received from LLM model.")

                    cleaned_text = extract_json_str(raw_text)
                    parsed = LLMGradingOutputSchema.model_validate_json(cleaned_text)
                    
                    # Clamp marks within valid range [0, max_marks]
                    parsed.obtained_marks = max(0.0, min(parsed.obtained_marks, max_marks))
                    return parsed

                except Exception as e:
                    last_exception = e
                    logger.warning(f"OmniRoute attempt {attempt}/{max_retries} failed: {e}")
                    if attempt < max_retries:
                        await asyncio.sleep(1.0 * attempt)

            logger.error(f"All {max_retries} OmniRoute attempts failed at {url}: {last_exception}")
            return LLMGradingOutputSchema(
                obtained_marks=0.0,
                feedback=f"LLM Grading Gateway Error: {str(last_exception)}",
                is_correct=False
            )
