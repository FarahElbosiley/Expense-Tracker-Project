# Field Technician Expense Tracker

A Streamlit app for field technicians to log out-of-pocket road expenses in Arabic or English. Technicians can type an expense message, attach a receipt photo, or do both. Gemini extracts structured expense records, and the app saves verified records to a local SQLite database (`expenses.db`).

Supported categories are Fuel, Parking, Spare Parts, Meals, Transport, and Other. The app supports multiple clear expenses in one message and photo-only receipts.

## Features

- **Chat and receipt upload:** Enter informal Arabic/English text, attach JPG/PNG/WEBP receipts, or use a photo-only receipt.
- **Structured extraction:** Gemini uses a Pydantic response schema to return expense category, exact amount, currency, description, optional expense date, and response language.
- **No guessing:** An expense with a missing, unclear, or unreadable amount is not added to the saved list. If other expenses in the same message are clear, those clear expenses can still be saved while the app asks for clarification about the uncertain one.
- **Retry and error handling:** Gemini calls are attempted up to 3 times total, with 2-second and 4-second waits between attempts. Extraction or database failures are shown to the technician instead of failing silently.
- **Saved expenses dashboard:** View saved records, filter by technician and category, see totals for EGP records, count receipt-photo records, and export the filtered records to CSV.
- **Technician attribution:** The technician name entered in the sidebar is attached to every saved expense. If it is blank, the database stores `Unknown`.

## Requirements

- Python 3.10 or newer
- A Gemini API key
- Internet access for Gemini extraction

## Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   ```

   Windows:

   ```bash
   .venv\Scripts\activate
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root:

   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

   You can copy `.env.example` and replace the placeholder. `.env` is ignored by Git.

4. Run the app:

   ```bash
   streamlit run app.py
   ```

   Streamlit prints a local URL, usually `http://localhost:8501`.

## Using the App

1. Enter the technician name in the sidebar.
   Changing the technician name resets the chat messages, attached receipt, and chat draft so the next submission starts a clean session.
2. On **Submit Expense (Chat)**, type an expense message, attach a receipt photo, or both.
3. Send the message or receipt.
4. Clear expenses are saved immediately. If details are uncertain, the app asks a clarification question and does not save the uncertain expense.
5. Open **Saved Expenses** to filter, inspect, and export records.

Example text:

```text
دفعت 120 بنزين و 30 ركنة
```

The app can extract both clear expenses from that message.

## Data Storage

- SQLite database: `expenses.db` in the current working directory
- Table: `expenses`
- Database initialization happens automatically when `app.py` starts.
- Saved fields include technician, category, amount, currency, description, expense date, source text, receipt-photo flag, and creation timestamp.

The dashboard's **Total Amount (EGP)** metric sums only records whose currency is `EGP`. Records with other currencies remain visible but are not included in that metric.

## Configuration

- `GEMINI_API_KEY`: required Gemini API key, read from `.env` or the process environment
- `GEMINI_API_KEY` is loaded by `python-dotenv` when `app.py` starts.
- The model is currently configured in `app.py` as `gemini-3.5-flash-lite`.
- Gemini retry count is currently configured as 3 attempts total.

## Troubleshooting

- **API key is missing:** Confirm `.env` contains `GEMINI_API_KEY=...`, restart Streamlit, or set the variable in your shell.
- **Could not process your expense:** Keep the receipt and retry. The app attempts Gemini extraction 3 times before showing the final error.
- **Could not read attached image:** Upload a valid JPG, JPEG, PNG, or WEBP image.
- **Database save failure:** Keep the receipt and retry. The app shows a database error for the specific expense that could not be saved.
- **No expenses shown:** Submit a clear expense first, or change the dashboard filters.

## Project Files

- `app.py`: Streamlit page configuration, sidebar navigation, database initialization, and Gemini service setup
- `data/database.py`: SQLite schema and expense save/query operations
- `data/gemini_service.py`: Gemini API call, structured response schema, and retry logic
- `domain/models.py`: Pydantic extraction and saved-record models
- `ui/chat_page.py`: chat, receipt upload, extraction, clarification, and save flow
- `ui/expenses_page.py`: dashboard filters, metrics, table, and CSV export
