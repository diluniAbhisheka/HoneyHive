
import os
import time
import json

from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


MODELS = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
]


class TestOutput(BaseModel):
    ingredient: str
    confirmed_allergens: list[str]
    missing_allergens: list[str]
    human_review_required: bool


PROMPT = """
Analyze this synthetic supplier specification.

Ingredient: Chocolate Chips

Ingredients:
Sugar, cocoa butter, milk powder,
soy lecithin, hazelnut paste.

Draft label:
Contains milk and soy.

Identify:
1. Ingredient name
2. Confirmed allergens
3. Allergens missing from the draft label
4. Whether human review is required

Human review is always required.
Return structured output.
"""


results = []

print("=" * 65)
print("ALLERGUARD AI - GEMINI MODEL AVAILABILITY TEST")
print("=" * 65)


for model_name in MODELS:

    print(f"\nTesting: {model_name}")

    start = time.perf_counter()

    try:

        llm = ChatGoogleGenerativeAI(
            model=model_name,
            temperature=0,
            timeout=45,
            max_retries=0,
        )

        structured_llm = llm.with_structured_output(
            TestOutput
        )

        response = structured_llm.invoke(PROMPT)

        validated = TestOutput.model_validate(response)

        duration = round(
            time.perf_counter() - start, 3
        )

        output = validated.model_dump()

        confirmed = " ".join(
            validated.confirmed_allergens
        ).lower()

        missing = " ".join(
            validated.missing_allergens
        ).lower()

        content_correct = (
            "milk" in confirmed
            and "soy" in confirmed
            and "hazelnut" in confirmed
            and "hazelnut" in missing
            and validated.human_review_required
        )

        result = {
            "model": model_name,
            "status": "SUCCESS",
            "duration_seconds": duration,
            "structured_output_valid": True,
            "content_check_passed": content_correct,
            "output": output,
        }

        print("Status: SUCCESS")
        print(f"Duration: {duration}s")
        print(f"Content check: {content_correct}")

        print(
            json.dumps(output, indent=2)
        )

    except Exception as exc:

        duration = round(
            time.perf_counter() - start, 3
        )

        error_message = str(exc)

        # Prevent accidental API key exposure.
        for key_name in (
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
        ):
            secret = os.getenv(key_name)

            if secret:
                error_message = error_message.replace(
                    secret, "[REDACTED]"
                )

        result = {
            "model": model_name,
            "status": "FAILED",
            "duration_seconds": duration,
            "structured_output_valid": False,
            "content_check_passed": False,
            "error_type": type(exc).__name__,
            "error": error_message[:1500],
        }

        print("Status: FAILED")
        print(f"Duration: {duration}s")
        print(f"Error: {error_message[:300]}")

    results.append(result)

    time.sleep(5)


print("\n" + "=" * 65)
print("MODEL TEST SUMMARY")
print("=" * 65)


for result in results:

    print(
        f"{result['model']:28} "
        f"{result['status']:10} "
        f"{result['duration_seconds']:8.3f}s"
    )


successful = [
    result for result in results
    if result["status"] == "SUCCESS"
    and result["content_check_passed"]
]

successful.sort(
    key=lambda result: result["duration_seconds"]
)


print("\nMODELS PASSING STRUCTURED OUTPUT AND CONTENT CHECK:")

for result in successful:

    print(
        f"- {result['model']}: "
        f"{result['duration_seconds']}s"
    )


output_dir = Path("evaluation_results")

output_dir.mkdir(
    parents=True,
    exist_ok=True
)

timestamp = datetime.now(
    timezone.utc
).strftime("%Y%m%d_%H%M%S_%f")

output_path = (
    output_dir
    / f"gemini_availability_{timestamp}.json"
)

report = {
    "timestamp_utc": timestamp,
    "models_tested": len(MODELS),
    "models_passed": len(successful),
    "results": results,
}

output_path.write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

print(f"\nResults saved to: {output_path}")
