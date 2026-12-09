
import os

import ollama

def test_model():
    installed_models = ollama.list().models
    available_names = [model.model for model in installed_models]
    model_name = os.getenv("OLLAMA_MODEL") or next(iter(available_names), None)
    if not model_name or model_name not in available_names:
        raise RuntimeError(
            "Select a model already installed in Ollama before running this check."
        )

    response = ollama.chat(
        model=model_name,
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
