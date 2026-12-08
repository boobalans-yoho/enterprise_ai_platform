"""OpenRouter-compatible chat completion client."""

import json
import os
import urllib.error
import urllib.request

from app.services.retry import retry_call
from app.services.rate_limiter import RateLimiter
from app.services.token_counter import TokenCounter
from app.services.cost_tracker import CostTracker


class LLMClientError(Exception):
    """Base exception for LLM client errors."""


class TransientLLMError(LLMClientError):
    """An error that may succeed if retried."""


class LLMClient:
    """
    Simple synchronous chat-completion client.

    Reads:
        OPENROUTER_API_KEY
        OPENROUTER_MODEL
        OPENROUTER_BASE_URL (optional)
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: int = 60,
        rate_limiter: RateLimiter | None = None,
        cost_tracker: CostTracker | None = None,
    ):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.model = model or os.getenv(
            "OPENROUTER_MODEL",
            "nvidia/nemotron-3.5-lightning:free",
        )
        self.base_url = (
            base_url
            or os.getenv(
                "OPENROUTER_BASE_URL",
                "https://openrouter.ai/api/v1",
            )
        ).rstrip("/")

        self.timeout = timeout
        self.rate_limiter = rate_limiter or RateLimiter(
            max_requests=60,
            window_seconds=60,
        )
        self.cost_tracker = cost_tracker or CostTracker()
        self.token_counter = TokenCounter()

    def _send_request(
        self,
        payload: dict,
        max_tokens: int,
    ) -> dict:
        """Send one HTTP request to the chat completion endpoint."""

        if not self.api_key:
            raise LLMClientError(
                "OPENROUTER_API_KEY is missing. Add it to your .env file."
            )

        self.rate_limiter.acquire()

        url = f"{self.base_url}/chat/completions"

        body = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "Enterprise AI Platform",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                response_data = response.read().decode("utf-8")
                return json.loads(response_data)

        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode(
                "utf-8", errors="replace"
            )

            message = (
                f"LLM API returned HTTP {exc.code}: {error_body}"
            )

            if exc.code == 429 or exc.code >= 500:
                raise TransientLLMError(message) from exc

            raise LLMClientError(message) from exc

        except urllib.error.URLError as exc:
            raise TransientLLMError(
                f"Could not connect to LLM API: {exc}"
            ) from exc

        except (TimeoutError, json.JSONDecodeError) as exc:
            raise TransientLLMError(
                f"LLM request failed: {exc}"
            ) from exc

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 1000,
        model: str | None = None,
    ) -> str:
        """Send chat messages and return the assistant response."""

        if not isinstance(messages, list) or not messages:
            raise ValueError("messages must be a non-empty list")

        selected_model = model or self.model

        payload = {
            "model": selected_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        response = retry_call(
            self._send_request,
            payload,
            max_tokens,
            max_attempts=3,
            delay=1,
            backoff=2,
            exceptions=(TransientLLMError,),
        )

        try:
            answer = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMClientError(
                "Unexpected response format from LLM provider"
            ) from exc

        if not isinstance(answer, str):
            answer = str(answer)

        usage = response.get("usage", {})

        input_tokens = usage.get(
            "prompt_tokens",
            self.token_counter.count_messages(messages),
        )
        output_tokens = usage.get(
            "completion_tokens",
            self.token_counter.count_text(answer),
        )

        self.cost_tracker.record_usage(
            model=selected_model,
            input_tokens=int(input_tokens),
            output_tokens=int(output_tokens),
        )

        return answer

    def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1000,
        model: str | None = None,
    ) -> str:
        """Send a single prompt and return the assistant response."""

        messages = []

        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        return self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model,
        )

    def generate(self, prompt: str, **kwargs) -> str:
        """Compatibility alias for complete()."""

        return self.complete(prompt, **kwargs)


_default_client = None


def get_llm_client() -> LLMClient:
    """Return a reusable default LLM client."""

    global _default_client

    if _default_client is None:
        _default_client = LLMClient()

    return _default_client


def chat_completion(messages: list[dict], **kwargs) -> str:
    """Convenience function for chat completion."""

    return get_llm_client().chat(messages, **kwargs)


def generate_completion(prompt: str, **kwargs) -> str:
    """Convenience function for single-prompt completion."""

    return get_llm_client().complete(prompt, **kwargs)