from typing import Dict, Any, Tuple
from google import genai
from google.genai import types
from app.config import settings
from app.agents.git_agent.prompts import EXPLANATION_SYSTEM_PROMPT, build_explanation_prompt

_CLIENT_CACHE: Dict[Tuple[str, int, int], genai.Client] = {}


def get_gemini_client(api_key: str, timeout_ms: int, retry_attempts: int) -> genai.Client:
    """Reuse a configured genai.Client with explicit bounded timeout & retry policy."""
    key = (api_key, timeout_ms, retry_attempts)
    client = _CLIENT_CACHE.get(key)
    if client is None:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout_ms,
                retry_options=types.HttpRetryOptions(
                    attempts=retry_attempts,
                    initial_delay=0.5,
                    max_delay=2.0,
                ),
            ),
        )
        _CLIENT_CACHE[key] = client
    return client


class LLMExplanationService:
    @staticmethod
    def generate_explanation(evidence: Dict[str, Any]) -> str:
        """
        Uses Gemini to generate an evidence-driven explanation of the risk score.
        Bounded timeout prevents multi-minute stalls during API demand spikes.
        """
        if not settings.LLM_API_KEY:
            return "LLM API Key not configured. Explanation unavailable."

        timeout_ms = int(max(1.0, settings.LLM_TIMEOUT_SECONDS) * 1000)
        client = get_gemini_client(settings.LLM_API_KEY, timeout_ms=timeout_ms, retry_attempts=2)
        prompt = build_explanation_prompt(evidence)

        try:
            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=EXPLANATION_SYSTEM_PROMPT,
                    temperature=0.2,
                ),
            )
            return response.text
        except Exception as e:
            return f"Failed to generate explanation: {str(e)}"
