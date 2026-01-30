"""Tests for ollama_client module."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from ollama_client import (
    HTTP_OK,
    OllamaClient,
    OllamaConnectionError,
    OllamaGenerationError,
    check_ollama_available,
)


class TestOllamaClient:
    """Tests for OllamaClient class."""

    @pytest.mark.asyncio
    async def test_is_available_success(self) -> None:
        """Test is_available returns True when Ollama responds."""
        async with OllamaClient() as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK

            with patch.object(client._client, "get", new_callable=AsyncMock) as mock_get:
                mock_get.return_value = mock_response
                result = await client.is_available()

            assert result is True
            mock_get.assert_called_once()

    @pytest.mark.asyncio
    async def test_is_available_connection_error(self) -> None:
        """Test is_available returns False on connection error."""
        async with OllamaClient() as client:
            with patch.object(client._client, "get", new_callable=AsyncMock) as mock_get:
                mock_get.side_effect = httpx.ConnectError("Connection refused")
                result = await client.is_available()

            assert result is False

    @pytest.mark.asyncio
    async def test_model_exists_found(self) -> None:
        """Test model_exists returns True when model is in list."""
        async with OllamaClient(model="qwen2.5:32b") as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {
                "models": [
                    {"name": "qwen2.5:32b"},
                    {"name": "llama3:8b"},
                ]
            }

            with patch.object(client._client, "get", new_callable=AsyncMock) as mock_get:
                mock_get.return_value = mock_response
                result = await client.model_exists()

            assert result is True

    @pytest.mark.asyncio
    async def test_model_exists_not_found(self) -> None:
        """Test model_exists returns False when model not in list."""
        async with OllamaClient(model="nonexistent:model") as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {
                "models": [{"name": "qwen2.5:32b"}]
            }

            with patch.object(client._client, "get", new_callable=AsyncMock) as mock_get:
                mock_get.return_value = mock_response
                result = await client.model_exists()

            assert result is False

    @pytest.mark.asyncio
    async def test_generate_success(self) -> None:
        """Test generate returns response text."""
        async with OllamaClient() as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {"response": "Hello, world!"}

            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.return_value = mock_response
                result = await client.generate("Say hello")

            assert result == "Hello, world!"

    @pytest.mark.asyncio
    async def test_generate_with_system_prompt(self) -> None:
        """Test generate includes system prompt in payload."""
        async with OllamaClient() as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {"response": "Hello!"}

            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.return_value = mock_response
                await client.generate("Say hello", system="You are helpful")

            call_args = mock_post.call_args
            payload = call_args.kwargs["json"]
            assert payload["system"] == "You are helpful"

    @pytest.mark.asyncio
    async def test_generate_connection_error(self) -> None:
        """Test generate raises OllamaConnectionError on connection failure."""
        async with OllamaClient() as client:
            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.side_effect = httpx.ConnectError("Connection refused")

                with pytest.raises(OllamaConnectionError):
                    await client.generate("Say hello")

    @pytest.mark.asyncio
    async def test_generate_timeout_error(self) -> None:
        """Test generate raises OllamaGenerationError on timeout."""
        async with OllamaClient() as client:
            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.side_effect = httpx.TimeoutException("Timed out")

                with pytest.raises(OllamaGenerationError, match="timed out"):
                    await client.generate("Say hello")

    @pytest.mark.asyncio
    async def test_generate_json_success(self) -> None:
        """Test generate_json parses JSON response."""
        async with OllamaClient() as client:
            json_data = [{"key": "value"}]
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {"response": json.dumps(json_data)}

            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.return_value = mock_response
                result = await client.generate_json("Return JSON")

            assert result == json_data

    @pytest.mark.asyncio
    async def test_generate_json_with_markdown_code_block(self) -> None:
        """Test generate_json extracts JSON from markdown code block."""
        async with OllamaClient() as client:
            json_data = {"key": "value"}
            markdown_response = f"```json\n{json.dumps(json_data)}\n```"
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {"response": markdown_response}

            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.return_value = mock_response
                result = await client.generate_json("Return JSON")

            assert result == json_data

    @pytest.mark.asyncio
    async def test_generate_json_invalid_json(self) -> None:
        """Test generate_json raises error on invalid JSON."""
        async with OllamaClient() as client:
            mock_response = MagicMock()
            mock_response.status_code = HTTP_OK
            mock_response.json.return_value = {"response": "not valid json"}

            with patch.object(client._client, "post", new_callable=AsyncMock) as mock_post:
                mock_post.return_value = mock_response

                with pytest.raises(OllamaGenerationError, match="Failed to parse JSON"):
                    await client.generate_json("Return JSON")

    def test_context_manager_required(self) -> None:
        """Test client raises error when not used as context manager."""
        client = OllamaClient()

        async def attempt_call() -> None:
            await client.is_available()

        with pytest.raises(Exception, match="must be used as async context manager"):
            asyncio.run(attempt_call())


class TestCheckOllamaAvailable:
    """Tests for check_ollama_available function."""

    @pytest.mark.asyncio
    async def test_available_with_model(self) -> None:
        """Test returns True when Ollama is available with model."""

        mock_response = MagicMock()
        mock_response.status_code = HTTP_OK
        mock_response.json.return_value = {
            "models": [{"name": "qwen2.5:32b"}]
        }

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get.return_value = mock_response
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock()
            mock_client_cls.return_value = mock_client

            available, msg = await check_ollama_available(model="qwen2.5:32b")

        assert available is True
        assert "ready" in msg.lower()

    @pytest.mark.asyncio
    async def test_model_not_found(self) -> None:
        """Test returns False when model is not available."""
        mock_response = MagicMock()
        mock_response.status_code = HTTP_OK
        mock_response.json.return_value = {
            "models": [{"name": "other-model"}]
        }

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get.return_value = mock_response
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock()
            mock_client_cls.return_value = mock_client

            available, msg = await check_ollama_available(model="qwen2.5:32b")

        assert available is False
        assert "not found" in msg.lower()

    @pytest.mark.asyncio
    async def test_connection_error(self) -> None:
        """Test returns False on connection error (invalid endpoint)."""
        # Test with invalid endpoint that will fail to connect
        available, msg = await check_ollama_available(
            endpoint="http://127.0.0.1:99999"  # Invalid port
        )

        assert available is False
        # Should get either "cannot connect" or "connection timed out" or similar
        assert "connect" in msg.lower() or "timed out" in msg.lower() or "failed" in msg.lower()
