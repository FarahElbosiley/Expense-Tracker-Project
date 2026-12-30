import pandas as pd
import streamlit as st
from data.database import ExpenseDatabase


def render_expenses_page(db: ExpenseDatabase) -> None:
    st.title("Saved Expenses")

    records = db.get_all_expenses()
    if not records:
        st.info(
            "No expenses have been saved yet. Go to **Submit Expense (Chat)** to add one."
        )
        return

    df = pd.DataFrame([record.model_dump() for record in records])

    col1, col2 = st.columns(2)
    with col1:
        categories = ["All"] + sorted(df["category"].unique().tolist())
        selected_cat = st.selectbox("Filter by Category", categories)
    with col2:
        techs = ["All"] + sorted(df["technician"].unique().tolist())
        selected_tech = st.selectbox("Filter by Technician", techs)

    filtered = df.copy()
    if selected_cat != "All":
        filtered = filtered[filtered["category"] == selected_cat]
    if selected_tech != "All":
        filtered = filtered[filtered["technician"] == selected_tech]

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Records", len(filtered))
    m2.metric(
        "Total Amount (EGP)",
        f"{filtered[filtered['currency'] == 'EGP']['amount'].sum():,.2f}",
    )
    m3.metric("With Receipt Photo", int(filtered["has_receipt_image"].sum()))

    display_cols = [
        "id",
        "created_at",
        "technician",
        "category",
        "amount",
        "currency",
        "description",
        "expense_date",
        "has_receipt_image",
        "source_text",
    ]
    st.dataframe(
        filtered[display_cols],
        use_container_width=True,
        hide_index=True,
    )

    csv_data = filtered[display_cols].to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="Export to CSV",
        data=csv_data,
        file_name="saved_expenses.csv",
        mime="text/csv",
    )