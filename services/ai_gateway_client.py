"""
AI Gateway Client Service

This service provides a clean interface for DataForge components
to interact with the AI Gateway. The gateway provides a unified
OpenAI-compatible API for all AI providers (Claude, GPT, Gemini, etc.)

Location: services/ai_gateway_client.py
"""

import os
import json
import logging
import hashlib
from typing import Optional, List, Dict, Any, AsyncGenerator, Union
from datetime import datetime
from contextlib import asynccontextmanager
from enum import Enum

import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMS & CONSTANTS
# =============================================================================

class AIProvider(str, Enum):
    """Supported AI providers via the AI Gateway"""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"
    BEDROCK = "bedrock"
    AZURE = "azure"
    OLLAMA = "ollama"
    GROQ = "groq"
    MISTRAL = "mistral"


class AIUseCase(str, Enum):
    """DataForge AI use cases with dedicated virtual keys"""
    FIELD_MAPPING = "field_mapping"
    PROFILING = "profiling"
    DEDUP = "dedup"
    QUALITY = "quality"
    EMBEDDINGS = "embeddings"
    GENERAL = "general"


# Default models per provider
DEFAULT_MODELS = {
    AIProvider.ANTHROPIC: "claude-sonnet-4-20250514",
    AIProvider.OPENAI: "gpt-4o",
    AIProvider.GEMINI: "gemini-1.5-pro",
    AIProvider.OLLAMA: "llama3.2",
}

# Virtual key environment variable mapping
VIRTUAL_KEY_ENV_MAP = {
    AIUseCase.FIELD_MAPPING: "AI_GATEWAY_VK_FIELD_MAPPING",
    AIUseCase.PROFILING: "AI_GATEWAY_VK_PROFILING",
    AIUseCase.DEDUP: "AI_GATEWAY_VK_DEDUP",
    AIUseCase.QUALITY: "AI_GATEWAY_VK_QUALITY",
    AIUseCase.EMBEDDINGS: "AI_GATEWAY_VK_EMBEDDINGS",
}


# =============================================================================
# PYDANTIC MODELS
# =============================================================================

class ChatMessage(BaseModel):
    """Standard chat message format"""
    role: str  # "system", "user", "assistant"
    content: str


class TokenUsage(BaseModel):
    """Token usage information"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionChoice(BaseModel):
    """A single completion choice"""
    index: int = 0
    message: ChatMessage
    finish_reason: Optional[str] = None


class ChatCompletionResponse(BaseModel):
    """Response from chat completion"""
    id: str
    model: str
    choices: List[ChatCompletionChoice]
    usage: Optional[TokenUsage] = None
    created: Optional[int] = None


class AIGatewayHealthResponse(BaseModel):
    """AI Gateway health check response"""
    status: str
    version: Optional[str] = None
    uptime_seconds: Optional[int] = None


# =============================================================================
# EXCEPTIONS
# =============================================================================

class AIGatewayError(Exception):
    """Base exception for AI Gateway errors"""
    def __init__(self, message: str, status_code: Optional[int] = None, details: Optional[Dict] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class AIGatewayConnectionError(AIGatewayError):
    """Connection to AI Gateway failed"""
    pass


class AIGatewayRateLimitError(AIGatewayError):
    """Rate limit exceeded"""
    pass


class AIGatewayBudgetExceededError(AIGatewayError):
    """Budget limit exceeded"""
    pass


class AIGatewayProviderError(AIGatewayError):
    """AI provider returned an error"""
    pass


# =============================================================================
# AI GATEWAY CLIENT
# =============================================================================

class AIGatewayClient:
    """
    Client for interacting with the AI Gateway.

    The AI Gateway provides a unified OpenAI-compatible API for all providers.
    This client handles:
    - Chat completions (streaming and non-streaming)
    - Embeddings
    - Virtual key management for governance
    - Error handling and retries

    Usage:
        client = AIGatewayClient(use_case=AIUseCase.FIELD_MAPPING)
        response = await client.chat_completion(
            messages=[{"role": "user", "content": "Hello!"}],
            model="claude-sonnet-4-20250514"
        )
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        virtual_key: Optional[str] = None,
        use_case: Optional[AIUseCase] = None,
        timeout: float = 120.0,
        max_retries: int = 3,
    ):
        """
        Initialize AI Gateway client.

        Args:
            base_url: AI Gateway URL (default: from AI_GATEWAY_BASE_URL env)
            virtual_key: Explicit virtual key for governance
            use_case: Use case to auto-select virtual key
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts for transient errors
        """
        self.base_url = base_url or os.getenv("AI_GATEWAY_BASE_URL", "http://ai-gateway:8080")
        self.timeout = float(os.getenv("AI_GATEWAY_TIMEOUT_SECONDS", timeout))
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

        # Determine virtual key
        if virtual_key:
            self.virtual_key = virtual_key
        elif use_case and use_case in VIRTUAL_KEY_ENV_MAP:
            env_var = VIRTUAL_KEY_ENV_MAP[use_case]
            self.virtual_key = os.getenv(env_var)
        else:
            self.virtual_key = None

        self.use_case = use_case

        logger.debug(
            f"AIGatewayClient initialized: base_url={self.base_url}, "
            f"use_case={use_case}, virtual_key={'set' if self.virtual_key else 'none'}"
        )

    def _build_headers(self) -> Dict[str, str]:
        """Build request headers including virtual key if set"""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.virtual_key:
            headers["x-bf-vk"] = self.virtual_key
        return headers

    @asynccontextmanager
    async def _get_client(self):
        """Get or create async HTTP client with connection pooling"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout),
                headers=self._build_headers(),
                limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
            )
        try:
            yield self._client
        except httpx.ConnectError as e:
            logger.error(f"Failed to connect to AI Gateway at {self.base_url}: {e}")
            raise AIGatewayConnectionError(
                f"Cannot connect to AI Gateway at {self.base_url}",
                details={"error": str(e)}
            )

    async def close(self):
        """Close the HTTP client and release resources"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self):
        """Async context manager entry"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()

    def _handle_error_response(self, response: httpx.Response) -> None:
        """Handle error responses from AI Gateway"""
        try:
            error_data = response.json()
        except json.JSONDecodeError:
            error_data = {"message": response.text}

        status_code = response.status_code
        message = error_data.get("error", {}).get("message") or error_data.get("message", "Unknown error")

        if status_code == 429:
            if "budget" in message.lower():
                raise AIGatewayBudgetExceededError(message, status_code, error_data)
            raise AIGatewayRateLimitError(message, status_code, error_data)
        elif status_code >= 500:
            raise AIGatewayProviderError(f"AI provider error: {message}", status_code, error_data)
        else:
            raise AIGatewayError(message, status_code, error_data)

    # =========================================================================
    # CHAT COMPLETION APIs
    # =========================================================================

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        response_format: Optional[Dict[str, Any]] = None,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> ChatCompletionResponse:
        """
        Send a chat completion request to the AI Gateway.

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model identifier (e.g., "claude-sonnet-4-20250514", "gpt-4o")
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (0-1)
            response_format: Optional format specification
            system_prompt: Optional system prompt to prepend
            **kwargs: Additional provider-specific parameters

        Returns:
            ChatCompletionResponse with generated content
        """
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            **kwargs
        }

        if response_format:
            payload["response_format"] = response_format

        logger.debug(f"Chat completion request: model={model}, messages={len(messages)}")

        async with self._get_client() as client:
            response = await client.post("/v1/chat/completions", json=payload)

            if response.status_code != 200:
                self._handle_error_response(response)

            data = response.json()

            choices = [
                ChatCompletionChoice(
                    index=c.get("index", i),
                    message=ChatMessage(
                        role=c["message"]["role"],
                        content=c["message"]["content"]
                    ),
                    finish_reason=c.get("finish_reason")
                )
                for i, c in enumerate(data.get("choices", []))
            ]

            usage = None
            if data.get("usage"):
                usage = TokenUsage(**data["usage"])

            return ChatCompletionResponse(
                id=data.get("id", ""),
                model=data.get("model", model),
                choices=choices,
                usage=usage,
                created=data.get("created")
            )

    async def chat_completion_json(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        temperature: float = 0.3,
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Chat completion with JSON response parsing.

        Returns:
            Parsed JSON dict from the response
        """
        response = await self.chat_completion(
            messages=messages,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            response_format={"type": "json_object"},
            system_prompt=system_prompt,
        )

        if not response.choices:
            raise ValueError("AI Gateway returned empty choices array")
        content = response.choices[0].message.content

        # Clean potential markdown code fences
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        return json.loads(content.strip())

    async def chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-sonnet-4-20250514",
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion responses."""
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        async with self._get_client() as client:
            async with client.stream("POST", "/v1/chat/completions", json=payload) as response:
                if response.status_code != 200:
                    await response.aread()
                    self._handle_error_response(response)

                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            if chunk.get("choices"):
                                delta = chunk["choices"][0].get("delta", {})
                                if "content" in delta and delta["content"]:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue

    # =========================================================================
    # EMBEDDINGS API
    # =========================================================================

    async def create_embedding(
        self,
        text: str,
        model: str = "text-embedding-3-small"
    ) -> List[float]:
        """Create embedding vector for a single text."""
        payload = {"model": model, "input": text}

        async with self._get_client() as client:
            response = await client.post("/v1/embeddings", json=payload)

            if response.status_code != 200:
                self._handle_error_response(response)

            data = response.json()
            if not data.get("data"):
                raise ValueError("Embedding response contains no data")
            return data["data"][0]["embedding"]

    async def create_embeddings_batch(
        self,
        texts: List[str],
        model: str = "text-embedding-3-small"
    ) -> List[List[float]]:
        """Create embeddings for multiple texts in a single request."""
        payload = {"model": model, "input": texts}

        async with self._get_client() as client:
            response = await client.post("/v1/embeddings", json=payload)

            if response.status_code != 200:
                self._handle_error_response(response)

            data = response.json()
            sorted_data = sorted(data["data"], key=lambda x: x["index"])
            return [item["embedding"] for item in sorted_data]

    # =========================================================================
    # HEALTH & MANAGEMENT APIs
    # =========================================================================

    async def health_check(self) -> AIGatewayHealthResponse:
        """Check AI Gateway health."""
        async with self._get_client() as client:
            response = await client.get("/health")

            if response.status_code != 200:
                raise AIGatewayConnectionError(
                    f"AI Gateway health check failed: {response.status_code}"
                )

            data = response.json()
            return AIGatewayHealthResponse(
                status=data.get("status", "unknown"),
                version=data.get("version"),
                uptime_seconds=data.get("uptime_seconds"),
            )

    async def get_usage_stats(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get usage statistics from AI Gateway management API"""
        params = {}
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date

        async with self._get_client() as client:
            response = await client.get("/management/v1/logs/summary", params=params)

            if response.status_code != 200:
                self._handle_error_response(response)

            return response.json()

    async def list_virtual_keys(self) -> List[Dict[str, Any]]:
        """List all virtual keys from AI Gateway"""
        async with self._get_client() as client:
            response = await client.get("/management/v1/governance/virtual-keys")

            if response.status_code != 200:
                self._handle_error_response(response)

            return response.json()

    async def get_provider_status(self) -> Dict[str, Any]:
        """Get status of all configured providers"""
        async with self._get_client() as client:
            response = await client.get("/management/v1/providers")

            if response.status_code != 200:
                self._handle_error_response(response)

            return response.json()


# =============================================================================
# FACTORY FUNCTIONS
# =============================================================================

def get_ai_gateway_client(
    use_case: Union[AIUseCase, str] = AIUseCase.GENERAL,
    **kwargs
) -> AIGatewayClient:
    """
    Factory function to get a configured AI Gateway client.

    Args:
        use_case: AI use case (determines virtual key for governance)
        **kwargs: Additional arguments passed to AIGatewayClient

    Returns:
        Configured AIGatewayClient instance
    """
    if isinstance(use_case, str):
        try:
            use_case = AIUseCase(use_case)
        except ValueError:
            use_case = AIUseCase.GENERAL

    return AIGatewayClient(use_case=use_case, **kwargs)


async def check_ai_gateway_available() -> bool:
    """
    Quick check if AI Gateway is available.

    Returns:
        True if AI Gateway is healthy, False otherwise
    """
    client = AIGatewayClient()
    try:
        health = await client.health_check()
        return health.status == "healthy" or health.status == "ok"
    except Exception as e:
        logger.warning(f"AI Gateway health check failed: {e}")
        return False
    finally:
        await client.close()


def compute_request_hash(messages: List[Dict], model: str, **params) -> str:
    """Compute a hash for caching/dedup purposes."""
    content = json.dumps({
        "messages": messages,
        "model": model,
        **params
    }, sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()
