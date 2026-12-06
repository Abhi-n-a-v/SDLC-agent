
import ollama

MODEL = "qwen3:4b"

def test_model():
    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": """
                You are an expert Software Requirements Engineer.
                Your responsibility is to analyze software ideas
                and convert them into structured requirements.
                """
            },
            {
                "role": "user",
                "content": """
                Develop a Hospital Management System with
                patient registration, doctor appointments,
                billing and medical records.

                Identify five functional requirements
                and five non-functional requirements.
                """
            }
        ]
    )

    print("\n===== LOCAL SDLC MODEL OUTPUT =====\n")
    print(response["message"]["content"])


if __name__ == "__main__":
    test_model()
