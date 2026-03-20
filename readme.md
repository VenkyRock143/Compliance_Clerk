# 🗂️ The Compliance Clerk
### Intelligent Document Extraction Tool

> Automatically extracts data from government PDF documents (eChallan & NA Permission) and outputs a clean, formatted Excel report — powered by Groq AI (LLaMA 3.3 70B).

---

## 📌 What This Does

Instead of manually opening hundreds of PDF files and copying data into spreadsheets, you run one command and the tool handles everything:

1. Reads the PDF (digital or scanned)
2. Sends the text to an LLM for intelligent extraction
3. Validates the structured JSON output
4. Writes every record as a row in Excel
5. Logs every AI call to a local SQLite database for auditing

Currently supports two document types:
- **eChallan** — Telangana Traffic Police violation records
- **NA Permission** — Non-Agricultural land permission orders

---

## 🏗️ Project Structure

```
compliance_clerk/
├── src/
│   ├── __init__.py
│   ├── pdf_parser.py          # extracts text from PDFs (with OCR fallback)
│   ├── llm_extractor.py       # sends text to Groq AI, retries on bad JSON
│   ├── schema_validator.py    # Pydantic models enforce correct JSON shape
│   ├── audit_logger.py        # logs every AI call to SQLite
│   └── excel_reporter.py      # writes results to formatted Excel
├── data/
│   ├── input/                 # drop your PDFs here
│   └── output/                # Excel reports appear here
├── tests/
│   └── test_schema_validator.py
├── main.py                    # CLI entry point
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## ⚙️ Requirements

- Python 3.10+
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract) *(only needed for scanned PDFs)*
- A free Groq API key from [console.groq.com](https://console.groq.com)

---

## 🚀 Setup — Do This Once

### 1. Clone the repository

```bash
git clone https://github.com/your-username/compliance_clerk.git
cd compliance_clerk
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

**Windows:**
```bash
venv\Scripts\activate
```

**Mac / Linux:**
```bash
source venv/bin/activate
```

You should see `(venv)` appear at the start of your terminal prompt.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Groq API key

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Open `.env` and paste your key:

```
GROQ_API_KEY=gsk_your_actual_key_here
```

> ⚠️ Never commit this file. It is already listed in `.gitignore`.

### 5. Create the data folders

**Mac / Linux:**
```bash
mkdir -p data/input data/output
```

**Windows:**
```bash
mkdir data\input
mkdir data\output
```

---

## ▶️ How to Run

### Process a single PDF

```bash
# eChallan document
python main.py process data/input/your_file.pdf --type echallan

# NA Permission document
python main.py process data/input/your_file.pdf --type na_permission
```

**Example terminal output:**
```
[1/3] Extracting text from: challan.pdf
      Got 1638 characters
[2/3] Sending to LLM for extraction...
      LLM extracted 9 record(s)
      Found 9 record(s)
[3/3] Writing to Excel report...
      Done! 9 rows written to data/output/compliance_report.xlsx
```

### Process an entire folder at once

```bash
python main.py batch data/input/ --type echallan
```

Processes every PDF in the folder, writes all records to the same Excel file. If one file fails, it prints the error and continues with the rest.

### Start fresh

The Excel report is cumulative — new records are appended to existing rows. To start a clean report:

```bash
# Windows
del data\output\compliance_report.xlsx

# Mac / Linux
rm data/output/compliance_report.xlsx
```

Then run the tool again.

---

## 📊 Excel Output

The report has two sheets — **eChallan** and **NA_Permission**.

### eChallan sheet columns

| Col | Column Name | Description |
|-----|-------------|-------------|
| A | S.No | Serial number from the document |
| B | Challan Number | Unique challan ID (e.g. JGL94IT224767947) |
| C | Vehicle Number | Registration plate number |
| D | Owner Name | Registered vehicle owner |
| E | Violation Date | Date of the violation (YYYY-MM-DD) |
| F | Violation Time | Time of the violation (HH:MM) |
| G | Place of Violation | Route or location where caught |
| H | Traffic PS | Police station that issued the challan |
| I | Offence Description | Full violation description |
| J | Violation Fine Amt | Individual offence fine amounts |
| K | Fine Amount | Total fine before user charges |
| L | User Charges | Processing charges (usually 35) |
| M | Total Fine | Fine + user charges |
| N | Total Amount | Final amount due |
| O | Payment Status | Paid / Unpaid |

The last row is a **Grand Total** row matching the total shown at the bottom of the original PDF.

### NA Permission sheet columns

| Col | Column Name | Description |
|-----|-------------|-------------|
| A | Survey Number | Land survey / hissa number |
| B | Land Area | Total area with units |
| C | Owner Name | Name of the land owner |
| D | Order Date | Date of the NA permission order |
| E | Authority Details | Issuing authority name and designation |
| F | Order Reference | Order or reference number |
| G | Purpose | Stated purpose of the permission |

---

## 🔍 Checking Audit Logs

Every AI call is logged to `data/compliance_audit.db`. To view recent logs:

```bash
python -c "
from src.audit_logger import get_recent_logs
logs = get_recent_logs(10)
for l in logs:
    print(l['file_name'], '| ok:', bool(l['parsed_ok']), '| error:', l['error_msg'])
"
```

Each log entry stores: file name, document type, exact prompt sent, raw AI response, success/failure flag, and any error message.

---

## 🛠️ Troubleshooting

**`401 Invalid API Key`**
Open `.env` and check your Groq key is pasted correctly — no spaces around `=`, no quote marks, starts with `gsk_`.

**`Model decommissioned` error**
Groq occasionally retires old models. Open `src/llm_extractor.py` and update:
```python
MODEL = "llama-3.3-70b-versatile"
```

**Only one row in Excel**
`init_report()` is probably being called inside the processing loop. Make sure it is only called once before the loop in `main.py`.

**`Got 0 characters` from PDF**
The PDF is scanned (image-only). Install Tesseract and add it to your system PATH — the tool will fall back to OCR automatically.

**`ModuleNotFoundError: No module named 'src'`**
You are not running from inside the `compliance_clerk/` folder, or your virtual environment is not activated. Check that `(venv)` appears in your terminal prompt.

---

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `groq` | >=0.9.0 | Groq API client for LLM calls |
| `pdfplumber` | >=0.10.3 | Extract text from digital PDFs |
| `pypdf` | >=4.2.0 | PDF page counting and utilities |
| `pytesseract` | >=0.3.10 | OCR for scanned PDFs |
| `pdf2image` | >=1.17.0 | Convert PDF pages to images for OCR |
| `pydantic` | >=2.7.0 | Schema validation and data modelling |
| `openpyxl` | >=3.1.2 | Create and write Excel files |
| `python-dotenv` | >=1.0.0 | Load API keys from .env file |
| `click` | >=8.1.7 | Command-line interface framework |

---

## 📝 Git Commit History

This project uses atomic commits — every meaningful change has its own commit:

```
chore: scaffold project structure and dependencies
feat: add PDF text extractor with OCR fallback strategy
feat: define Pydantic schemas for eChallan and NA permission documents
feat: implement SQLite audit logger for all LLM calls
feat: LLM extractor with schema enforcement and 3-attempt retry loop
feat: Excel reporter with styled headers and auto-column-width
feat: CLI entry point with single-file and batch processing commands
test: add schema validator unit tests
refactor: swap Anthropic SDK for Groq (llama3-70b) for faster inference
fix: raise max_tokens to 8192 to prevent truncated JSON responses
fix: loop over records list in main.py process command
feat: grand total row in Excel matching PDF format
docs: add README with setup and usage instructions
```

---

## 🧠 How It Works

```
PDF File
   │
   ▼
pdf_parser.py          → tries pdfplumber first (fast)
                         falls back to Tesseract OCR if text is sparse
   │
   ▼
llm_extractor.py       → sends raw text to Groq (LLaMA 3.3 70B)
                         retries up to 3 times if JSON is malformed
                         tells the LLM exactly what went wrong each retry
   │
   ▼
schema_validator.py    → Pydantic validates the JSON against the schema
                         raises an error if any required shape is wrong
   │
   ├──────────────────► audit_logger.py  → saves prompt + response to SQLite
   │
   ▼
excel_reporter.py      → appends one row per record to compliance_report.xlsx
                         adds Grand Total row after all records are written
```

---

*Built with Python · Groq (LLaMA 3.3 70B) · pdfplumber · Pydantic · openpyxl*