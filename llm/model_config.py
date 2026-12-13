
"""
Configuration for the local LLM.
Raspberry Pi 5 + Qwen2.5-1.5B + llama.cpp
"""

import os

# Local llama.cpp server
LLM_BASE_URL = os.getenv(
    "LLM_BASE_URL",
    "http://127.0.0.1:8080/v1"
)

LLM_CHAT_ENDPOINT = (
    f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
)

# Model configuration
LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "qwen2.5-1.5b-instruct"
)

# Optional API key
LLM_API_KEY = os.getenv("LLM_API_KEY", "")

# Text generation parameters
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 0.9
DEFAULT_MAX_TOKENS = 512

# Request timeout (seconds)
REQUEST_TIMEOUT = 120

# Maximum conversation history messages
MAX_HISTORY_MESSAGES = 10
