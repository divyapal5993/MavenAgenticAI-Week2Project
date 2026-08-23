"""Small Hugging Face Inference API wrapper."""

from __future__ import annotations

from huggingface_hub import InferenceClient


class HuggingFaceClient:
    def __init__(self, token: str, model: str, provider: str = "auto"):
        if not token or not model:
            raise ValueError("HF_TOKEN and HF_CHAT_MODEL must be configured.")
        self.client = InferenceClient(model=model, token=token, provider=provider, timeout=30)

    def complete(self, messages: list[dict], max_tokens: int = 250) -> str:
        response = self.client.chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=0,
        )
        return response.choices[0].message.content or ""
