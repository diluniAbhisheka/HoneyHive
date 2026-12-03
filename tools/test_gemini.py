"""Manual live Gemini API connectivity check (excluded from automated offline tests)."""

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


def main() -> None:
    load_dotenv()

    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")
    response = llm.invoke("Explain what an allergen is in one simple sentence.")

    print("\nGEMINI RESPONSE:")
    print(response.text)


if __name__ == "__main__":
    main()
