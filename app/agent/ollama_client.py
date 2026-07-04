"""Ollama client for communicating with local Ollama instance.

Provides the OllamaClient class that wraps the ollama Python library
with support for tool/function calling and conversation management.
"""

import json
from typing import Optional

import ollama

from . import vse_tools


class OllamaClient:
    """Client for communicating with local Ollama instance via tool-calling."""

    def __init__(self, model: str = "qwen3.5:9b-q4_K_M"):
        self.model = model
        self.tools = vse_tools.get_vse_tools()
        self.system_prompt = vse_tools.get_system_prompt()
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def reset_conversation(self):
        """Reset the conversation to just the system prompt."""
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def send_message(self, user_message: str) -> dict:
        """Send a message to Ollama, get back function calls or text response.

        Args:
            user_message: The user's input text.

        Returns:
            dict with keys "content" (str) and "tool_calls" (list).
        """
        self.messages.append({"role": "user", "content": user_message})

        response = ollama.chat(
            model=self.model,
            messages=self.messages,
            tools=self.tools,
        )

        reply = response["message"]
        self.messages.append(reply)

        return {
            "content": reply.get("content", ""),
            "tool_calls": reply.get("tool_calls", []),
        }

    def add_result(self, tool_call_id: str, result: str):
        """Add the result of a tool execution back to the conversation.

        Args:
            tool_call_id: Identifier for the tool call this result corresponds to.
            result: The string result from executing the tool.
        """
        self.messages.append({
            "role": "tool",
            "content": result,
            "tool_call_id": tool_call_id,
        })

    def get_conversation_history(self) -> list:
        """Get the full conversation history."""
        return self.messages
