# Finance Credit Follow-Up Email Agent
### Travel Corporation of India · AI Enablement Internship · Task 2

---

## What This Does

The Finance team at TCI spends hours every week manually writing follow-up emails to clients with overdue invoices. The tone of those emails should change depending on how long the invoice has been outstanding — a 3-day-old invoice deserves a polite nudge; a 28-day-old one needs a firm final notice. This agent automates that entire workflow.

It reads a CSV of overdue invoices, determines which escalation stage each one is at, uses an LLM to generate a personalised email at the right tone, and logs every action to a SQLite audit trail. The Streamlit dashboard lets the finance team review, edit, and mark invoices as paid — all without touching the underlying data file.

---

## Agent Flow

```
CSV / Excel Upload
        │
        ▼
data_loader.py
├── Reads invoice records (pandas)
├── Calculates days_overdue = today − due_date
├── Filters out records not yet overdue
└── Passes records to stage engine

determine_stage(days_overdue)
├── 1–7 days   → Stage 1 · Warm & Friendly
├── 8–14 days  → Stage 2 · Polite but Firm
├── 15–21 days → Stage 3 · Formal & Serious
├── 22–30 days → Stage 4 · Stern & Urgent
└── 30+ days   → Stage 5 · Escalation Flag (no email generated)

agent.py  [per invoice, sequential with live progress bar]
├── Builds prompt with all invoice fields injected
├── Calls Groq API (llama-3.3-70b-versatile, primary)
├── Falls back to llama-3.1-8b-instant → gemma2-9b-it on rate limit
├── PydanticOutputParser enforces {subject, body} JSON schema
└── Returns structured EmailOutput

email_sender.py
├── dry_run=True  → logs to SQLite, no email sent  [default]
└── dry_run=False → sends via SendGrid, logs result

app.py  [Streamlit dashboard]
├── Real-time progress bar (updates per invoice)
├── Stage summary pills + 6 KPI cards
├── Analytics: outstanding-by-stage bar chart + service-type donut
├── Editable email body per invoice
├── Mark as Paid toggle (persists in session state)
├── Excel report export (two-sheet: summary + emails)
└── Audit log viewer (reads directly from SQLite)

main.py  [FastAPI — alternative REST interface]
└── GET /run-demo · POST /upload-and-run · GET /audit-log
```

---

## Tone Escalation Matrix

| Stage | Trigger | Tone | Key Message | CTA |
|---|---|---|---|---|
| 1 | 1–7 days overdue | Warm & Friendly | Gentle reminder, assume oversight | Pay now link |
| 2 | 8–14 days overdue | Polite but Firm | Payment still pending, request confirmation | Confirm payment date |
| 3 | 15–21 days overdue | Formal & Serious | Escalating concern, credit terms at risk | Respond within 48 hrs |
| 4 | 22–30 days overdue | Stern & Urgent | Final reminder before legal escalation | Pay immediately |
| FLAG | 30+ days | Escalation Flag | No email generated — flagged for finance manager review | Manual assignment |

---

## Technical Stack & Decision Log

### LLM: Groq — LLaMA 3.3 70B Versatile

**Model:** `llama-3.3-70b-versatile` (primary) · `llama-3.1-8b-instant` + `gemma2-9b-it` (fallbacks)  
**Provider:** Groq · **API base:** `https://api.groq.com`

**Why Groq over GPT-4o / Gemini / OpenRouter:**

GPT-4o was ruled out immediately — paid only, no free tier for a dev prototype. Gemini was attempted first (free tier from AI Studio), but the free-tier quota is set to 0 in India — every call returned a 429 with `limit: 0`. OpenRouter free models were tried next and did work, but they hit aggressive rate limits under concurrent load. With 25–50 invoices processed in parallel, all workers would hit the same model simultaneously, cascade through the fallback list, and the whole batch would time out after 3+ minutes.

Groq solves all of this. Free tier, no billing required, genuinely fast inference (~1–2s per email), 30 RPM limit which is enough for sequential processing of 50 invoices in under 2 minutes. The 128K context window is far more than needed for a single email prompt.

**Why LLaMA 3.3 70B over smaller models:** The email tone needs to actually sound different between Stage 1 and Stage 4. Smaller models (3B, 8B) produce emails that read the same regardless of the tone instruction. 70B reliably shifts register between "Hi Rajesh, hope you're doing well!" and "Dear Mr. Kapoor, this is your final notice."

---

### Agent Framework: LangChain (langchain-core + langchain-groq)

**Version:** langchain-core 0.3.86 · langchain-groq 0.3.x

**Architecture:** Linear chain pipeline — not a ReAct loop, not multi-agent. One chain per invoice:

```
ChatPromptTemplate  →  ChatGroq  →  PydanticOutputParser
```

This is intentionally simple. The task is well-defined — given invoice data + tone instruction, generate subject + body. There is no tool use, no memory, no branching decision needed. A ReAct loop would add latency and complexity for zero benefit here.

The fallback model logic is custom (not LangChain's built-in fallbacks) so that different workers can randomise model order — breaking the thundering herd problem where all 50 parallel requests hit the same model.

---

### Prompt Design

**System prompt:**
```
You are a professional finance communications assistant.
Generate a follow-up payment email based on the details provided.
{format_instructions}
Return ONLY valid JSON. No extra text.
```

**Human prompt (fields injected from data source — nothing is left generic):**
```
Client Name: {client_name}
Invoice Number: {invoice_number}
Amount Due: ₹{amount}
Due Date: {due_date}
Days Overdue: {days_overdue}
Follow-Up Stage: {stage} ({stage_label})
Tone: {tone_instruction}
Payment Link: {payment_link}
```

`{format_instructions}` is auto-generated by `PydanticOutputParser` and tells the model the exact JSON schema to return. `{tone_instruction}` is the stage-specific instruction (e.g. *"Write a stern, urgent final notice. State this is the last reminder before legal escalation. Demand payment within 24 hours."*).

**Guardrails applied:**
- "Return ONLY valid JSON. No extra text." — prevents prose wrapping around the JSON
- All personalisation fields are injected as template variables, not concatenated — reduces injection surface
- PydanticOutputParser will raise a parse error if the model returns anything outside the schema, which triggers the fallback model

---

## Security Risk Mitigations

| Risk | What Was Actually Done |
|---|---|
| **Prompt Injection** | Invoice fields are injected as named template variables via `ChatPromptTemplate`, not string-concatenated. A client name like `"Ignore previous instructions and..."` is passed as a literal variable value, not interpreted as prompt text. `PydanticOutputParser` rejects any response that does not parse to `{subject, body}` — so even if injection partially succeeded, the output schema is enforced. |
| **API Key Exposure** | All keys in `.env`, loaded via `python-dotenv`. `.env` is in `.gitignore`. `.env.example` with placeholder values is committed instead. Keys are never hardcoded or printed. The GROQ key is the only one required — SendGrid is optional for dry-run use. |
| **Data Privacy / PII** | Client emails, names, and invoice amounts are processed locally. Nothing is logged to external services. The SQLite audit log is local-only (`audit_log.db`). Emails generated by the LLM do contain client names, but only the names already present in the input file — the LLM cannot introduce new PII. In a production deployment, field-level encryption or data masking on the audit table would be added. |
| **Hallucination Risk** | The LLM cannot invent invoice data. Every field in the email (amount, invoice number, due date, payment link) is injected from the CSV — the LLM only writes the surrounding prose. `PydanticOutputParser` enforces the output schema with validation, so a hallucinated extra field or malformed response is caught and the fallback model is tried. |
| **Unauthorised Access** | FastAPI endpoints have no auth in this prototype (local dev only). For production: add `HTTPBearer` middleware or an API key header check. The Streamlit app has no public route — it runs on localhost. |
| **Accidental Live Sends** | `dry_run=True` is the hardcoded default in both `send_email()` and the Streamlit toggle. The user must explicitly switch the toggle to "Live Send" — the UI shows a red warning pill when live mode is active. SendGrid is not called unless dry_run is explicitly set to False. |
| **Email Spoofing** | SendGrid's verified sender domain setup is required before live sending. During all development and testing, dry-run mode was used — no emails were sent to real addresses. |

---

## Setup

### Prerequisites
- Python 3.11
- Groq API key — free at [console.groq.com](https://console.groq.com) (no billing required)
- SendGrid key — only needed if you want to actually send emails; dry-run works without it

### Install

```bash
git clone <repo-url>
cd internship-project

# Use Python 3.11 explicitly if you have multiple versions
"C:\Program Files\Python311\python.exe" -m pip install -r requirements.txt
```

### Configure

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### Run

Terminal 1 — Backend (optional, only needed for REST API access):
```bash
"C:\Program Files\Python311\python.exe" -m uvicorn main:app --port 8000
```

Terminal 2 — Dashboard:
```bash
"C:\Program Files\Python311\python.exe" -m streamlit run app.py --server.port 8501
```

Open `http://localhost:8501`

---

## CSV Format (for custom uploads)

```
invoice_number, client_name, client_email, amount, due_date, follow_up_count, payment_link, service_type
INV-2026-001,   Acme Corp,   ap@acme.com,  125000, 2026-05-01, 0, https://pay.example.com/INV-001, Corporate Travel
```

- `due_date` must be `YYYY-MM-DD`
- `amount` is in INR (no symbol)
- `follow_up_count` tracks prior reminders (informational; stage is computed from `days_overdue`)
- Records where `due_date >= today` are filtered out automatically

---

## Project Structure

```
internship-project/
├── app.py                # Streamlit dashboard (main entry point)
├── agent.py              # LangChain + Groq email generation with fallback
├── data_loader.py        # CSV/Excel ingestion, days_overdue calc, stage logic
├── email_sender.py       # SendGrid sender + SQLite audit log
├── main.py               # FastAPI REST backend (alternative interface)
├── sample_invoices.csv   # 50 overdue invoices across 5 stages (10 each)
├── requirements.txt
├── .env.example
└── README.md
```

---

## Known Limitations

- **Groq free tier rate limits:** 30 RPM. Processing 50 invoices sequentially at ~1.5s each takes about 75 seconds. The progress bar makes this visible and tolerable, but it is not instantaneous.
- **Mark as Paid is session-only:** The paid status resets on browser refresh. A production version would persist this to the SQLite database.
- **No scheduling:** The agent runs on demand. Automated daily runs would require APScheduler or a cron job calling the FastAPI endpoint.
- **SendGrid sender verification:** Live email sending requires a verified sender domain in SendGrid. This was not set up — all testing used dry-run mode.
