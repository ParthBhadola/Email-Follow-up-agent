import os
import json
import sqlite3
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "audit_log.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS email_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            invoice_number TEXT,
            client_name TEXT,
            client_email TEXT,
            amount REAL,
            days_overdue INTEGER,
            stage INTEGER,
            stage_label TEXT,
            subject TEXT,
            body TEXT,
            send_status TEXT,
            dry_run INTEGER,
            escalated INTEGER
        )
    """)
    conn.commit()
    conn.close()


def log_email(record: dict, stage: int, email_data: dict, send_status: str, dry_run: bool):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO email_audit 
        (timestamp, invoice_number, client_name, client_email, amount,
         days_overdue, stage, stage_label, subject, body, send_status, dry_run, escalated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        record["invoice_number"],
        record["client_name"],
        record.get("client_email", ""),
        record["amount"],
        record["days_overdue"],
        stage,
        email_data.get("stage_label", "Escalation"),
        email_data["subject"],
        email_data["body"],
        send_status,
        int(dry_run),
        int(email_data.get("escalated", False)),
    ))
    conn.commit()
    conn.close()


def send_email(record: dict, stage: int, email_data: dict, dry_run: bool = True) -> str:
    init_db()

    if dry_run:
        status = "DRY_RUN"
        log_email(record, stage, email_data, status, dry_run=True)
        return status

    if email_data.get("escalated"):
        log_email(record, stage, email_data, "ESCALATED", dry_run=False)
        return "ESCALATED"

    try:
        sg = SendGridAPIClient(os.getenv("SENDGRID_API_KEY"))
        message = Mail(
            from_email=os.getenv("SENDER_EMAIL"),
            to_emails=record["client_email"],
            subject=email_data["subject"],
            plain_text_content=email_data["body"],
        )
        response = sg.send(message)
        status = f"SENT_{response.status_code}"
    except Exception as e:
        status = f"FAILED: {str(e)}"

    log_email(record, stage, email_data, status, dry_run=False)
    return status


def get_audit_log() -> list[dict]:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM email_audit ORDER BY timestamp DESC")
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows
