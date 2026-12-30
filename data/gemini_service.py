import os
import time
from typing import List, Optional
from google import genai
from google.genai import types
from PIL import Image
from domain.models import ExpenseExtractionResult


class GeminiExpenseService:
    SYSTEM_PROMPT = """
You are an expense-tracking assistant for field technicians who pay out-of-pocket for:
Fuel (بنزين / سولار), Parking (ركنة / جراج), Spare Parts (قطع غيار),
Meals (أكل / غداء / فطار), and Transport (مواصلات / انتقالات).

Technicians send informal Arabic (including Egyptian dialect) or English messages, multiple expenses in one message, or receipt photos with no text.

STRICT RULES:
1. NEVER guess, estimate, or invent an amount.
2. If a receipt is blurry, cut off, missing a total, or a message mentions an expense without a clear amount, DO NOT add that uncertain expense to the `expenses` list. Instead, set `needs_clarification = true` and write a clear, specific `clarification_question`.
3. If a message has 3 clear expenses, extract all 3 into `expenses`.
4. If a message has 2 clear expenses and 1 unclear expense, extract the 2 clear ones AND set `needs_clarification = true` to ask about the 1 unclear one.
5. Respond in the same language the technician used (Arabic or English). If they only sent a receipt image with no text, reply in English or Arabic matching the receipt language.
6. Set `response_language` to `Arabic` or `English`, matching the language of `assistant_reply` and `clarification_question`.
7. Write `description` in the same language as `response_language`.
"""

    def __init__(
        self,
        model: str = "gemini-3.5-flash-lite",
        api_key_env: str = "GEMINI_API_KEY",
        max_retries: int = 3,
    ) -> None:
        self.model = model
        self.api_key_env = api_key_env
        self.max_retries = max_retries

    def analyze_expense_message(
        self,
        user_text: str,
        image: Optional[Image.Image] = None,
        chat_history: Optional[List[dict]] = None,
    ) -> ExpenseExtractionResult:
        """
        Calls Gemini with structured outputs and retry logic.
        Raises RuntimeError with a user-friendly message if all retries fail.
        """
        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"API key is missing. Please set {self.api_key_env} in your .env file or environment variables."
            )

        client = genai.Client(api_key=api_key)
        contents = []

        if chat_history:
            recent = chat_history[-6:]
            context_lines = [
                f"{m['role'].capitalize()}: {m['content']}"
                for m in recent
                if m.get("content")
            ]
            if context_lines:
                contents.append(
                    "Recent conversation context:\n" + "\n".join(context_lines)
                )

        if user_text:
            contents.append(f"Latest technician message: {user_text}")
        else:
            contents.append("The technician uploaded a receipt image with no text.")

        if image is not None:
            contents.append(image)

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=self.SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        response_schema=ExpenseExtractionResult,
                        temperature=0.0,
                    ),
                )
                return ExpenseExtractionResult.model_validate_json(response.text)
            except Exception as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(2**attempt)
                else:
                    break

        raise RuntimeError(
            f"Could not process your expense after {self.max_retries} attempts. "
            f"Your expense was NOT saved. Please keep your receipt and try again. "
            f"(Details: {last_error})"
        )