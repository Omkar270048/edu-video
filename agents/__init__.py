import re
from typing import Type, TypeVar
import requests
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class BaseAgent:
    """Shared base class for agents communicating with local llama-server."""

    def __init__(
        self,
        api_url: str = "http://localhost:8080/v1/chat/completions",
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: int = 180,
    ):
        self.api_url = api_url
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

    def call_llm(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: dict | None = None,
    ) -> str:
        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }
        if response_format:
            payload["response_format"] = response_format

        response = requests.post(self.api_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

    def call_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        """Enforces JSON schema at the llama-server level and returns a Pydantic instance."""
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema.__name__,
                "strict": True,
                "schema": schema.model_json_schema(),
            },
        }
        raw = self.call_llm(system_prompt, user_prompt, response_format=response_format)
        return schema.model_validate_json(raw)

    @staticmethod
    def extract_code(raw_text: str, lang: str = "python") -> str:
        """Extracts Python code block from LLM output."""
        pattern = rf"```{lang}\s*(.*?)```"
        match = re.search(pattern, raw_text, re.DOTALL)
        if match:
            return match.group(1).strip()
        cleaned = re.sub(r"```(?:python)?\s*", "", raw_text)
        return re.sub(r"```\s*", "", cleaned).strip()