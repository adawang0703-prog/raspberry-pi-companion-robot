
"""
Prompt and conversation history manager.
"""

from .model_config import MAX_HISTORY_MESSAGES


DEFAULT_SYSTEM_PROMPT = """
You are a helpful AI assistant running locally
on a Raspberry Pi companion robot.

Your responsibilities:
1. Understand the user's questions.
2. Provide accurate and useful answers.
3. Communicate naturally and politely.
4. Maintain context during conversations.
5. Give concise answers when appropriate.
6. Never claim to perform an action that you
   have not actually performed.

Always respond in the same language as the user,
unless the user requests another language.
"""


def build_messages(user_text, history=None, system_prompt=None):
    """
    Build messages for the Chat Completions API.

    Args:
        user_text: Current user message.
        history: Previous conversation messages.
        system_prompt: Optional system prompt.

    Returns:
        List of API messages.
    """

    if not isinstance(user_text, str) or not user_text.strip():
        raise ValueError("User input cannot be empty.")

    if history is None:
        history = []

    if not isinstance(history, list):
        raise TypeError("History must be a list.")

    messages = [
        {
            "role": "system",
            "content": system_prompt or DEFAULT_SYSTEM_PROMPT
        }
    ]

    valid_history = []

    for item in history:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str) or not content.strip():
            continue

        valid_history.append({
            "role": role,
            "content": content
        })

    # Keep only the most recent messages.
    valid_history = valid_history[-MAX_HISTORY_MESSAGES:]

    messages.extend(valid_history)

    messages.append({
        "role": "user",
        "content": user_text.strip()
    })

    return messages


def update_history(history, user_text, assistant_text):
    """
    Update conversation history after a response.
    """

    if history is None:
        history = []

    updated = list(history)

    updated.extend([
        {
            "role": "user",
            "content": user_text
        },
        {
            "role": "assistant",
            "content": assistant_text
        }
    ])

    return updated[-MAX_HISTORY_MESSAGES:]
