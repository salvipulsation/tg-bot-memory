from google import genai
from google.genai import types

class LLMClient:
    def __init__(self, api_key: str, model: str):
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def answer(self, system_prompt: str, user_prompt: str) -> str:
        resp = self.client.models.generate_content(
            model=self.model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.2,
            ),
        )
        return resp.text or "Не удалось сформировать ответ."