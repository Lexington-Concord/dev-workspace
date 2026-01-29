"""
Ollama API client for local LLM pattern extraction.

Provides async interface to Ollama for generating pattern extractions
from session context. Uses qwen2.5:32b by default for best reasoning.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Load settings from config file
_CONFIG_PATH = Path(__file__).parent.parent / "config" / "settings.json"
_CONFIG: dict = {}
if _CONFIG_PATH.exists():
    try:
        _CONFIG = json.loads(_CONFIG_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        pass

# Configuration constants (env var > config file > default)
_ollama_config = _CONFIG.get("ollama", {})
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", _ollama_config.get("model", "qwen2.5:32b"))
DEFAULT_ENDPOINT = os.environ.get("OLLAMA_ENDPOINT", _ollama_config.get("endpoint", "http://localhost:11434"))
GENERATE_TIMEOUT = 120.0  # seconds - pattern extraction can be slow
HEALTH_CHECK_TIMEOUT = 5.0  # seconds
HTTP_OK = 200


class OllamaError(Exception):
    """Base exception for Ollama client errors."""


class OllamaConnectionError(OllamaError):
    """Raised when unable to connect to Ollama."""


class OllamaGenerationError(OllamaError):
    """Raised when generation fails."""


class OllamaClient:
    """Async client for Ollama API.

    Example:
        async with OllamaClient() as client:
            if await client.is_available():
                response = await client.generate("Extract patterns from...")
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        endpoint: str = DEFAULT_ENDPOINT,
    ) -> None:
        """Initialize Ollama client.

        Args:
            model: Model name to use for generation.
            endpoint: Ollama API base URL.
        """
        self.model = model
        self.endpoint = endpoint.rstrip("/")
        self._client: object = None

    async def __aenter__(self) -> OllamaClient:
        """Enter async context manager."""
        import httpx

        self._client = httpx.AsyncClient(timeout=GENERATE_TIMEOUT)
        return self

    async def __aexit__(self, exc_type: type | None, exc_val: Exception | None, exc_tb: object) -> None:
        """Exit async context manager."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _get_client(self) -> object:
        """Get the HTTP client, raising if not in context manager."""
        if self._client is None:
            msg = "OllamaClient must be used as async context manager"
            raise OllamaError(msg)
        return self._client

    async def is_available(self) -> bool:
        """Check if Ollama is running and responsive.

        Returns:
            True if Ollama is available, False otherwise.
        """
        import httpx

        client = self._get_client()
        try:
            response = await client.get(
                f"{self.endpoint}/api/tags",
                timeout=HEALTH_CHECK_TIMEOUT,
            )
            return response.status_code == HTTP_OK
        except httpx.RequestError:
            return False

    async def model_exists(self) -> bool:
        """Check if the configured model is available.

        Returns:
            True if model exists, False otherwise.
        """
        import httpx

        client = self._get_client()
        try:
            response = await client.get(
                f"{self.endpoint}/api/tags",
                timeout=HEALTH_CHECK_TIMEOUT,
            )
            if response.status_code != HTTP_OK:
                return False

            data = response.json()
            models = data.get("models", [])
            return any(m.get("name", "").startswith(self.model) for m in models)
        except (httpx.RequestError, json.JSONDecodeError):
            return False

    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.1,
    ) -> str:
        """Generate a completion from Ollama.

        Args:
            prompt: The user prompt.
            system: Optional system prompt.
            temperature: Sampling temperature (lower = more deterministic).

        Returns:
            Generated text response.

        Raises:
            OllamaConnectionError: If connection to Ollama fails.
            OllamaGenerationError: If generation fails.
        """
        import httpx

        client = self._get_client()

        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }

        if system:
            payload["system"] = system

        try:
            response = await client.post(
                f"{self.endpoint}/api/generate",
                json=payload,
                timeout=GENERATE_TIMEOUT,
            )

            if response.status_code != HTTP_OK:
                msg = f"Ollama returned status {response.status_code}: {response.text}"
                raise OllamaGenerationError(msg)

            data = response.json()
            return str(data.get("response", ""))

        except httpx.ConnectError as e:
            msg = f"Cannot connect to Ollama at {self.endpoint}"
            raise OllamaConnectionError(msg) from e
        except httpx.TimeoutException as e:
            msg = f"Ollama request timed out after {GENERATE_TIMEOUT}s"
            raise OllamaGenerationError(msg) from e
        except httpx.RequestError as e:
            msg = f"Ollama request failed: {e}"
            raise OllamaGenerationError(msg) from e

    async def generate_stream(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.1,
    ) -> AsyncIterator[str]:
        """Generate a completion with streaming output.

        Args:
            prompt: The user prompt.
            system: Optional system prompt.
            temperature: Sampling temperature.

        Yields:
            Text chunks as they are generated.

        Raises:
            OllamaConnectionError: If connection to Ollama fails.
            OllamaGenerationError: If generation fails.
        """
        import httpx

        client = self._get_client()

        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
            },
        }

        if system:
            payload["system"] = system

        try:
            async with client.stream(
                "POST",
                f"{self.endpoint}/api/generate",
                json=payload,
                timeout=GENERATE_TIMEOUT,
            ) as response:
                if response.status_code != HTTP_OK:
                    msg = f"Ollama returned status {response.status_code}"
                    raise OllamaGenerationError(msg)

                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield str(data["response"])
                        except json.JSONDecodeError:
                            continue

        except httpx.ConnectError as e:
            msg = f"Cannot connect to Ollama at {self.endpoint}"
            raise OllamaConnectionError(msg) from e
        except httpx.TimeoutException as e:
            msg = f"Ollama stream timed out after {GENERATE_TIMEOUT}s"
            raise OllamaGenerationError(msg) from e

    async def generate_json(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.1,
    ) -> list[dict] | dict:
        """Generate and parse JSON output from Ollama.

        Args:
            prompt: The user prompt (should request JSON output).
            system: Optional system prompt.
            temperature: Sampling temperature.

        Returns:
            Parsed JSON object or array.

        Raises:
            OllamaGenerationError: If generation or JSON parsing fails.
        """
        response = await self.generate(prompt, system, temperature)

        # Try to extract JSON from response (may have markdown code blocks)
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
        json_str = json_match.group(1) if json_match else response.strip()

        try:
            result = json.loads(json_str)
            if isinstance(result, list | dict):
                return result
            msg = f"Expected JSON object or array, got {type(result).__name__}"
            raise OllamaGenerationError(msg)
        except json.JSONDecodeError as e:
            msg = f"Failed to parse JSON from Ollama response: {e}\nResponse: {response[:500]}"
            raise OllamaGenerationError(msg) from e


async def check_ollama_available(
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
) -> tuple[bool, str]:
    """Check Ollama availability and model status.

    Args:
        endpoint: Ollama API endpoint.
        model: Model name to check.

    Returns:
        Tuple of (available, status_message).
    """
    import httpx

    try:
        async with httpx.AsyncClient(timeout=HEALTH_CHECK_TIMEOUT) as client:
            # Check server
            response = await client.get(f"{endpoint}/api/tags")
            if response.status_code != HTTP_OK:
                return False, f"Ollama returned status {response.status_code}"

            # Check model
            data = response.json()
            models = data.get("models", [])
            model_names = [m.get("name", "") for m in models]

            if any(name.startswith(model) for name in model_names):
                return True, f"Ollama ready with {model}"
            return False, f"Model {model} not found. Available: {', '.join(model_names)}"

    except httpx.ConnectError:
        return False, f"Cannot connect to Ollama at {endpoint}"
    except httpx.TimeoutException:
        return False, "Ollama connection timed out"
    except Exception as e:
        return False, f"Ollama check failed: {e}"


def run_sync(coro: object) -> object:
    """Run an async coroutine synchronously.

    Args:
        coro: Coroutine to run.

    Returns:
        Coroutine result.
    """
    return asyncio.run(coro)  # type: ignore[arg-type]


if __name__ == "__main__":
    # Simple test
    async def test() -> None:
        available, msg = await check_ollama_available()
        print(f"Status: {msg}")

        if available:
            async with OllamaClient() as client:
                response = await client.generate("Say hello in one word.")
                print(f"Response: {response}")

    asyncio.run(test())
