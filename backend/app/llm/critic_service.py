import json
from typing import Dict, Any, List
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from app.config import settings
from app.agents.git_agent.prompts import CRITIC_SYSTEM_PROMPT, build_critic_prompt

class CriticValidation(BaseModel):
    valid: bool = Field(description="Whether the explanation accurately reflects the deterministic evidence without hallucination.")
    feedback: str = Field(description="If not valid, specific instructions on what needs to be fixed.")

class CriticService:
    @staticmethod
    def validate_explanation(explanation: str, findings: List[Dict[str, Any]], risk_score: float) -> Dict[str, Any]:
        """
        Uses Gemini with Structured Outputs to validate the explanation against the ground-truth evidence.
        """
        if not settings.LLM_API_KEY:
            return {"valid": True, "feedback": ""} # Pass through if no LLM
            
        client = genai.Client(api_key=settings.LLM_API_KEY)
        prompt = build_critic_prompt(explanation, findings, risk_score)

        try:
            response = client.models.generate_content(
                model=settings.LLM_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=CRITIC_SYSTEM_PROMPT,
                    temperature=0.0,
                    response_mime_type="application/json",
                    response_schema=CriticValidation,
                )
            )
            return json.loads(response.text)
        except Exception as e:
            print(f"Critic failed to evaluate: {e}")
            return {"valid": True, "feedback": ""}
