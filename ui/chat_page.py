import io
import streamlit as st
from PIL import Image
from data.database import ExpenseDatabase
from data.gemini_service import GeminiExpenseService


ARABIC_CATEGORIES = {
    "Fuel": "وقود",
    "Parking": "ركنة",
    "Spare Parts": "قطع غيار",
    "Meals": "أكل",
    "Transport": "مواصلات",
    "Other": "أخرى",
}


def _format_saved_line(
    row_id: int,
    category: str,
    amount: float,
    currency: str,
    description: str,
    language: str,
) -> str:
    if language == "Arabic":
        return (
            f"- **تم الحفظ #{row_id}:** {ARABIC_CATEGORIES.get(category, category)} "
            f"— **{amount:g} {currency}** ({description})"
        )
    return (
        f"- **Saved #{row_id}:** {category} "
        f"— **{amount:g} {currency}** ({description})"
    )


def _format_db_error(
    category: str,
    amount: float,
    currency: str,
    error: Exception,
    language: str,
) -> str:
    if language == "Arabic":
        return (
            f"فشل حفظ **{ARABIC_CATEGORIES.get(category, category)} "
            f"({amount:g} {currency})** في قاعدة البيانات. "
            f"يرجى الاحتفاظ بالإيصال وإعادة المحاولة. ({error})"
        )
    return (
        f"Failed to save **{category} ({amount:g} {currency})** "
        f"to the database. Please keep your receipt and retry. ({error})"
    )


def render_chat_page(
    db: ExpenseDatabase,
    gemini_service: GeminiExpenseService,
    technician_name: str,
) -> None:
    st.title("Submit Road Expenses")
    st.caption(
        "Write a message in Arabic or English (e.g., `دفعت 120 بنزين و 30 ركنة`), "
        "attach a receipt photo, or both."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("image_bytes"):
                st.image(msg["image_bytes"], width=260)
            if msg.get("error"):
                st.error(msg["error"])

    uploaded_file = st.file_uploader(
        "Attach receipt photo (optional)",
        type=["png", "jpg", "jpeg", "webp"],
        key="receipt_uploader",
    )

    user_text = st.chat_input(
        "Type your expense here... (or press Enter after attaching a photo)",
        key="expense_chat_input",
    )

    if user_text is not None or (uploaded_file is not None and st.button("Send Receipt")):
        text_to_send = (user_text or "").strip()
        image_obj = None
        image_bytes = None

        if uploaded_file is not None:
            try:
                image_bytes = uploaded_file.getvalue()
                image_obj = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            except Exception as img_err:
                st.error(
                    f"Could not read the attached image file. Please upload a valid JPG, PNG, or WEBP photo. ({img_err})"
                )
                st.stop()

        if not text_to_send and image_obj is None:
            st.warning("Please type a message or attach a receipt photo before sending.")
            st.stop()

        st.session_state.messages.append(
            {
                "role": "user",
                "content": text_to_send or "_[Attached receipt photo]_",
                "image_bytes": image_bytes,
            }
        )
        with st.chat_message("user"):
            st.markdown(text_to_send or "_[Attached receipt photo]_")
            if image_bytes:
                st.image(image_bytes, width=260)

        with st.chat_message("assistant"):
            with st.spinner("Reading expense details..."):
                try:
                    result = gemini_service.analyze_expense_message(
                        user_text=text_to_send,
                        image=image_obj,
                        chat_history=st.session_state.messages[:-1],
                    )

                    language = result.response_language
                    saved_lines = []
                    for exp in result.expenses:
                        try:
                            row_id = db.save_expense(
                                expense=exp,
                                technician=technician_name,
                                source_text=text_to_send,
                                has_receipt_image=image_obj is not None,
                            )
                            saved_lines.append(
                                _format_saved_line(
                                    row_id,
                                    exp.category,
                                    exp.amount,
                                    exp.currency,
                                    exp.description,
                                    language,
                                )
                            )
                        except Exception as db_err:
                            err_msg = _format_db_error(
                                exp.category,
                                exp.amount,
                                exp.currency,
                                db_err,
                                language,
                            )
                            st.error(err_msg)
                            st.session_state.messages.append(
                                {"role": "assistant", "content": "", "error": err_msg}
                            )

                    reply_parts = [result.assistant_reply]
                    if saved_lines:
                        reply_parts.append("\n" + "\n".join(saved_lines))

                    if result.needs_clarification and result.clarification_question:
                        clarification_label = (
                            "يلزم توضيح (لم يتم الحفظ بعد)"
                            if language == "Arabic"
                            else "Needs clarification (not saved yet)"
                        )
                        reply_parts.append(
                            f"\n\n⚠️ **{clarification_label}:** {result.clarification_question}"
                        )

                    full_reply = "\n".join(reply_parts)
                    st.markdown(full_reply)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": full_reply}
                    )

                except Exception as err:
                    error_text = f"**Error:** {err}"
                    st.error(error_text)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": "", "error": error_text}
                    )