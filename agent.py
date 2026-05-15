from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
import os, time, random
from dotenv import load_dotenv
from groq import RateLimitError

load_dotenv()

GROQ_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "gemma2-9b-it",
]

STAGE_CONFIG = {
    1: {
        "label": "Warm & Friendly",
        "tone_instruction": "Write a warm, friendly reminder. Be polite and assume it was an oversight. Keep it short and positive.",
    },
    2: {
        "label": "Polite but Firm",
        "tone_instruction": "Write a polite but firm follow-up. Acknowledge no response to prior reminder. Request payment confirmation date.",
    },
    3: {
        "label": "Formal & Serious",
        "tone_instruction": "Write a formal, serious email. Mention this is the third reminder. State impact on credit terms. Request response within 48 hours.",
    },
    4: {
        "label": "Stern & Urgent",
        "tone_instruction": "Write a stern, urgent final notice. State this is the last reminder before legal escalation. Demand payment within 24 hours.",
    },
}


class EmailOutput(BaseModel):
    subject: str = Field(description="Email subject line")
    body: str = Field(description="Full email body text")


parser = PydanticOutputParser(pydantic_object=EmailOutput)

prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a professional finance communications assistant.
Generate a follow-up payment email based on the details provided.
{format_instructions}
Return ONLY valid JSON. No extra text."""),
    ("human", """
Client Name: {client_name}
Invoice Number: {invoice_number}
Amount Due: ₹{amount}
Due Date: {due_date}
Days Overdue: {days_overdue}
Follow-Up Stage: {stage} ({stage_label})
Tone: {tone_instruction}
Payment Link: {payment_link}

Generate the email subject and body. Address the client formally. Include all invoice details inline.
""")
])


def _make_chain(model: str):
    llm = ChatGroq(
        model=model,
        groq_api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.4,
    )
    return prompt | llm | parser


def generate_email(record: dict, stage: int) -> dict:
    if stage > 4:
        return {
            "subject": "ESCALATED – Manual Review Required",
            "body": f"Invoice #{record['invoice_number']} for ₹{record['amount']} is {record['days_overdue']} days overdue. This record has been flagged for legal/finance team review.",
            "stage_label": "Escalation Flag",
            "escalated": True,
        }

    config = STAGE_CONFIG[stage]
    invoke_args = {
        "client_name": record["client_name"],
        "invoice_number": record["invoice_number"],
        "amount": record["amount"],
        "due_date": record["due_date"],
        "days_overdue": record["days_overdue"],
        "stage": stage,
        "stage_label": config["label"],
        "tone_instruction": config["tone_instruction"],
        "payment_link": record.get("payment_link", "https://pay.example.com/invoice/" + record["invoice_number"]),
        "format_instructions": parser.get_format_instructions(),
    }

    last_error = None
    models = random.sample(GROQ_MODELS, len(GROQ_MODELS))
    for model in models:
        try:
            result = _make_chain(model).invoke(invoke_args)
            return {
                "subject": result.subject,
                "body": result.body,
                "stage_label": config["label"],
                "escalated": False,
            }
        except RateLimitError as e:
            last_error = e
            time.sleep(3 + random.random() * 2)
            continue
        except Exception as e:
            last_error = e
            time.sleep(1)
            continue

    raise RuntimeError(f"All Groq models failed. Last error: {last_error}")
