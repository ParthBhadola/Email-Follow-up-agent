from fastapi import FastAPI, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
import tempfile, os, asyncio
from concurrent.futures import ThreadPoolExecutor

from data_loader import load_records, determine_stage, get_sample_data
from agent import generate_email
from email_sender import send_email, get_audit_log

app = FastAPI(title="Credit Follow-Up Email Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

executor = ThreadPoolExecutor(max_workers=3)


def process_record(record: dict, dry_run: bool) -> dict:
    stage = determine_stage(record["days_overdue"], record.get("follow_up_count", 0))
    email_data = generate_email(record, stage)
    status = send_email(record, stage, email_data, dry_run=dry_run)
    return {
        "invoice_number": record["invoice_number"],
        "client_name": record["client_name"],
        "amount": record["amount"],
        "days_overdue": record["days_overdue"],
        "stage": stage,
        "stage_label": email_data.get("stage_label", "Escalation Flag"),
        "subject": email_data["subject"],
        "body": email_data["body"],
        "status": status,
        "escalated": email_data.get("escalated", False),
    }


@app.get("/")
def root():
    return {"status": "Credit Follow-Up Agent is running"}


@app.get("/run-demo")
async def run_demo(dry_run: bool = Query(default=True)):
    records = get_sample_data()
    loop = asyncio.get_event_loop()
    tasks = [loop.run_in_executor(executor, process_record, r, dry_run) for r in records]
    results = await asyncio.gather(*tasks)
    return {"total": len(results), "dry_run": dry_run, "results": list(results)}


@app.post("/upload-and-run")
async def upload_and_run(file: UploadFile = File(...), dry_run: bool = Query(default=True)):
    suffix = ".csv" if file.filename.endswith(".csv") else ".xlsx"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        records = load_records(tmp_path)
    finally:
        os.unlink(tmp_path)

    loop = asyncio.get_event_loop()
    tasks = [loop.run_in_executor(executor, process_record, r, dry_run) for r in records]
    results = await asyncio.gather(*tasks)
    return {"total": len(results), "dry_run": dry_run, "results": list(results)}


@app.get("/audit-log")
def audit_log():
    return get_audit_log()
