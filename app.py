import streamlit as st
from dotenv import load_dotenv
from data.database import ExpenseDatabase
from data.gemini_service import GeminiExpenseService
from ui.chat_page import render_chat_page
from ui.expenses_page import render_expenses_page

load_dotenv()

st.set_page_config(
    page_title="Field Technician Expense Logger",
    page_icon="🧾",
    layout="wide",
)

db = ExpenseDatabase(db_path="expenses.db")
db.init_db()
gemini_service = GeminiExpenseService(model="gemini-3.5-flash-lite", max_retries=3)

st.sidebar.title("Expense Tracker")
page = st.sidebar.radio(
    "Navigate",
    ["Submit Expense (Chat)", "Saved Expenses"],
)


def reset_chat_for_technician_change() -> None:
    current_name = st.session_state.technician_name
    previous_name = st.session_state.get("_previous_technician_name")
    if previous_name is not None and current_name != previous_name:
        st.session_state.messages = []
        st.session_state.pop("receipt_uploader", None)
        st.session_state.pop("expense_chat_input", None)
    st.session_state["_previous_technician_name"] = current_name


if "_previous_technician_name" not in st.session_state:
    st.session_state["_previous_technician_name"] = ""

technician_name = st.sidebar.text_input(
    "Technician Name",
    value="",
    key="technician_name",
    placeholder="e.g., Ahmed Ali",
    help="Attached to every saved expense so finance knows who to reimburse.",
    on_change=reset_chat_for_technician_change,
)

if page == "Submit Expense (Chat)":
    render_chat_page(
        db=db,
        gemini_service=gemini_service,
        technician_name=technician_name,
    )
elif page == "Saved Expenses":
    render_expenses_page(db=db)