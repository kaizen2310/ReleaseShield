from typing import Dict, Any
from google import genai
from google.genai import types
from app.config import settings
from app.agents.git_agent.prompts import EXPLANATION_SYSTEM_PROMPT, build_explanation_prompt

class LLMExplanationService:
    @staticmethod
    def generate_explanation(evidence: Dict[str, Any]) -> str:
        """
        Uses Gemini to generate an evidence-driven explanation of the risk score.
        """
        if not settings.LLM_API_KEY:
            return "LLM API Key not configured. Explanation unavailable."
            
        client = genai.Client(api_key=settings.LLM_API_KEY)
        prompt = build_explanation_prompt(evidence)

        try:
            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=EXPLANATION_SYSTEM_PROMPT,
                    temperature=0.2, # Keep it deterministic and factual
                )
            )
            return response.text
        except Exception as e:
            return f"Failed to generate explanation: {str(e)}"
