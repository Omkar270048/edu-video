import os
from google import genai


def get_gemini_client() -> genai.Client:
    """Initializes the Gemini client using GEMINI_API_KEY from the environment."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to your .env file.")
    return genai.Client(api_key=api_key)


def generate_text(prompt: str, model: str = "gemini-helium") -> str:
    """Sends a prompt to Gemini and returns the response text."""
    client = get_gemini_client()
    interaction = client.interactions.create(
        model=model,
        input=prompt,
    )
    return interaction.output_text


if __name__ == "__main__":
    # Quick standalone test
    print(generate_text("Explain how AI works in a few words"))