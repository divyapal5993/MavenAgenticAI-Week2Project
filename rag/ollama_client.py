"""Local Ollama client used for structured intent extraction."""

from __future__ import annotations

import httpx
from ollama import Client, ResponseError


class OllamaUnavailableError(RuntimeError):
    """Raised when the local Ollama service cannot be reached."""


class OllamaModelError(RuntimeError):
    """Raised when the configured model has not been installed."""


class OllamaClient:
    def __init__(self, model: str, base_url: str = "http://localhost:11434"):
        if not model:
            raise ValueError("OLLAMA_MODEL must be configured.")
        self.model = model
        # The first generation may need time to load the model into memory.
        self.client = Client(host=base_url, timeout=120.0)

    def check_ready(self) -> None:
        """Verify that Ollama is reachable and the configured model is installed."""
        try:
            self.client.show(self.model)
        except ResponseError as error:
            if error.status_code == 404:
                raise OllamaModelError(
                    f"Ollama model '{self.model}' is not installed. Run: ollama pull {self.model}"
                ) from error
            raise OllamaUnavailableError(f"Ollama returned an error: {error}") from error
        except Exception as error:
            raise OllamaUnavailableError(
                "Cannot connect to Ollama. Install/start Ollama and confirm http://localhost:11434 is available."
            ) from error

    def complete(self, messages: list[dict], response_schema: dict) -> str:
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                format=response_schema,
                think=False,
                options={"temperature": 0, "num_ctx": 4096, "num_predict": 200},
                keep_alive="10m",
                stream=False,
            )
        except httpx.ReadTimeout as error:
            raise OllamaUnavailableError(
                f"Ollama model '{self.model}' took too long to respond. Try again or configure a smaller model."
            ) from error
        except ResponseError as error:
            if error.status_code == 404:
                raise OllamaModelError(
                    f"Ollama model '{self.model}' is not installed. Run: ollama pull {self.model}"
                ) from error
            raise OllamaUnavailableError(f"Ollama returned an error: {error}") from error
        except Exception as error:
            raise OllamaUnavailableError(
                "Cannot connect to Ollama. Make sure the Ollama application is running."
            ) from error
        return response.message.content or ""
