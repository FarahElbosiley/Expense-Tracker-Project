from typing import List, Literal, Optional
from pydantic import BaseModel, Field

ExpenseCategory = Literal[
    "Fuel",
    "Parking",
    "Spare Parts",
    "Meals",
    "Transport",
    "Other",
]


class ExtractedExpense(BaseModel):
    category: ExpenseCategory = Field(description="Expense category.")
    amount: float = Field(
        description="Exact numeric amount spent. Only include if explicitly stated or clearly legible."
    )
    currency: str = Field(
        default="EGP",
        description="Currency code (e.g., EGP, USD). Default to EGP if not specified.",
    )
    description: str = Field(
        description="Brief description of what was purchased (in English or Arabic)."
    )
    expense_date: Optional[str] = Field(
        default=None,
        description="Date of the expense in YYYY-MM-DD format if mentioned or on the receipt.",
    )


class ExpenseExtractionResult(BaseModel):
    expenses: List[ExtractedExpense] = Field(
        default_factory=list,
        description="List of ONLY the expenses whose amounts are 100% certain and clearly readable.",
    )
    needs_clarification: bool = Field(
        description="True if ANY expense is missing an amount, has a blurry/unreadable receipt total, or is ambiguous."
    )
    clarification_question: Optional[str] = Field(
        default=None,
        description="A polite, specific question asking the technician to confirm the missing or unclear details.",
    )
    assistant_reply: str = Field(
        description="Brief natural reply summarizing what was extracted or asking for clarification (match the user's language: Arabic or English)."
    )
    response_language: Literal["Arabic", "English"] = Field(
        description="The language used for assistant_reply and clarification_question."
    )


class ExpenseRecord(BaseModel):
    id: int
    technician: str
    category: ExpenseCategory
    amount: float
    currency: str
    description: str
    expense_date: str
    source_text: str
    has_receipt_image: bool
    created_at: str