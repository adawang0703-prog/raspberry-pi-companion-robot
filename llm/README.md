
# LLM Module

## 1. Overview

This module provides the local Large Language Model
interface for the Raspberry Pi Companion Robot.

It communicates with a locally deployed Qwen2.5-1.5B
model through the OpenAI-compatible API provided by llama.cpp.

## 2. Directory Structure

```text
llm/
├── __init__.py
├── llm_client.py
├── model_config.py
├── prompt_manager.py
└── README.md
```

## 3. Requirements

- Raspberry Pi OS
- Python 3
- llama.cpp server
- Qwen2.5-1.5B-Instruct GGUF model

No additional Python packages are required.

## 4. Server Configuration

Default API address:

http://127.0.0.1:8080/v1

Chat completion endpoint:

http://127.0.0.1:8080/v1/chat/completions

Default model:

qwen2.5-1.5b-instruct

Environment variables:

- LLM_BASE_URL
- LLM_MODEL
- LLM_API_KEY

## 5. Basic Usage

```python
from llm import LLMClient

client = LLMClient()

response = client.generate_reply(
    user_text="Hello! Introduce yourself."
)

print(response)
```

## 6. Multi-turn Conversation

```python
from llm import LLMClient, update_history

client = LLMClient()

history = []

question = "My name is Alex."

answer = client.generate_reply(
    user_text=question,
    history=history
)

history = update_history(history, question, answer)

question = "What is my name?"

answer = client.generate_reply(
    user_text=question,
    history=history
)

history = update_history(history, question, answer)

print(answer)
```

## 7. Error Handling

The client raises RuntimeError if:

- The local LLM server is unavailable.
- The server returns an HTTP error.
- The API response is invalid.

Applications should catch these errors to prevent
the main controller from crashing.

## 8. Notes

- Inference runs locally on Raspberry Pi.
- Internet access is not required for inference.
- The GGUF model is stored outside the Git repository.
- Conversation history is temporarily maintained in memory.
- Persistent memory is handled by the memory module.

## 9. Maintainer

Person 2 - Local LLM Deployment and Integration
