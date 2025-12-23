"""Cerebras LLM client for GLM-4.6."""

import logging
from typing import Any

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from dc411.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class CerebrasClient:
    """Client for Cerebras Inference API with GLM-4.6."""

    def __init__(self):
        self.client = AsyncOpenAI(
            base_url=settings.cerebras_base_url,
            api_key=settings.cerebras_api_key,
        )
        self.model = settings.cerebras_model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def complete(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> str:
        """
        Generate a completion using GLM-4.6.

        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens in response

        Returns:
            Generated text response
        """
        logger.debug(f"Calling Cerebras with {len(messages)} messages")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )

        content = response.choices[0].message.content
        logger.debug(f"Cerebras response: {len(content)} chars")

        return content

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def complete_with_tools(
        self,
        messages: list[dict[str, str]],
        tools: list[dict[str, Any]],
        **kwargs: Any,
    ):
        """
        Generate a completion with tool calling support.

        GLM-4.6 supports tool calling for agentic tasks.

        Args:
            messages: List of message dicts
            tools: List of tool definitions

        Returns:
            Full response object including tool calls
        """
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            **kwargs,
        )
        return response

    async def stream(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 4096,
        **kwargs: Any,
    ):
        """
        Stream a completion response.

        Yields:
            Text chunks as they're generated
        """
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            **kwargs,
        )

        async for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

