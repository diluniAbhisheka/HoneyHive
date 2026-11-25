
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

response = llm.invoke(
    "Explain what an allergen is in one simple sentence."
)

print("\nGEMINI RESPONSE:")
print(response.text)
