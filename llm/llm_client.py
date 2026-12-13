
"""
Local LLM client for Raspberry Pi Companion Robot.

Uses the OpenAI-compatible API provided by llama.cpp.
"""

import json
import urllib.request
import urllib.error

from .model_config import (
    LLM_CHAT_ENDPOINT,
    LLM_MODEL,
    LLM_API_KEY,
    DEFAULT_TEMPERATURE,
    DEFAULT_TOP_P,
    DEFAULT_MAX_TOKENS,
    REQUEST_TIMEOUT
)

from .prompt_manager import build_messages


class LLMClient:
    """
    Client for communicating with the local LLM server.
    """

    def __init__(self):
        self.endpoint = LLM_CHAT_ENDPOINT
        self.model = LLM_MODEL

    def chat(
        self,
        messages,
        temperature=DEFAULT_TEMPERATURE,
        top_p=DEFAULT_TOP_P,
        max_tokens=DEFAULT_MAX_TOKENS
    ):
        """
        Send messages to the local LLM server.

        Returns:
            Generated assistant response.
        """

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "stream": False
        }

        headers = {
            "Content-Type": "application/json"
        }

        if LLM_API_KEY:
            headers["Authorization"] = (
                f"Bearer {LLM_API_KEY}"
            )

        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=REQUEST_TIMEOUT
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            return result["choices"][0]["message"]["content"]

        except urllib.error.HTTPError as error:
            details = error.read().decode(
                "utf-8", errors="replace"
            )

            raise RuntimeError(
                f"LLM HTTP error {error.code}: {details}"
            ) from error

        except urllib.error.URLError as error:
            raise RuntimeError(
                f"Cannot connect to LLM server: {error.reason}"
            ) from error

        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise RuntimeError(
                f"Invalid LLM response: {error}"
            ) from error

    def generate_reply(
        self,
        user_text,
        history=None,
        system_prompt=None,
        temperature=DEFAULT_TEMPERATURE,
        max_tokens=DEFAULT_MAX_TOKENS
    ):
        """
        Generate a response to the user's message.

        Args:
            user_text: User's current input.
            history: Previous conversation history.
            system_prompt: Optional custom system prompt.

        Returns:
            Assistant's response as a string.
        """

        messages = build_messages(
            user_text=user_text,
            history=history,
            system_prompt=system_prompt
        )

        return self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
