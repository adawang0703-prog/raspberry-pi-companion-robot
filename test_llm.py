
"""
Test script for the local LLM module.

Tests:
1. LLM client initialization
2. Single-turn conversation
3. Multi-turn conversation
4. Conversation history
"""

from llm import LLMClient, update_history


def main():

    # Initialize LLM client
    client = LLMClient()

    # Initialize conversation history
    history = []

    print("=" * 50)
    print(" Raspberry Pi Companion Robot - LLM Test")
    print("=" * 50)

    try:
        # Test 1: First conversation
        question1 = "Hello! Please introduce yourself."

        print("\n[TEST 1] Single-turn conversation")
        print("User:", question1)

        answer1 = client.generate_reply(
            user_text=question1,
            history=history
        )

        print("Assistant:", answer1)

        # Update conversation history
        history = update_history(
            history,
            question1,
            answer1
        )

        # Test 2: Multi-turn conversation
        question2 = "My name is Alex. Please remember it."

        print("\n[TEST 2] Multi-turn conversation")
        print("User:", question2)

        answer2 = client.generate_reply(
            user_text=question2,
            history=history
        )

        print("Assistant:", answer2)

        history = update_history(
            history,
            question2,
            answer2
        )

        # Test 3: Context retention
        question3 = "What is my name?"

        print("\n[TEST 3] Conversation context")
        print("User:", question3)

        answer3 = client.generate_reply(
            user_text=question3,
            history=history
        )

        print("Assistant:", answer3)

        print("\n" + "=" * 50)
        print("All LLM tests completed!")
        print("=" * 50)

    except Exception as error:
        print("\n[ERROR] LLM test failed:")
        print(error)


if __name__ == "__main__":
    main()
