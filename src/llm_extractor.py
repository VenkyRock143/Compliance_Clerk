# src/llm_extractor.py
import json
from groq import Groq
from src.schema_validator import parse_llm_response
from src.audit_logger import log_llm_call
from dotenv import load_dotenv

load_dotenv()

# Groq's fastest model — llama3-8b is free and very fast,
# use llama3-70b if you need higher accuracy on messy documents
MODEL = "llama3-70b-8192"

SYSTEM_PROMPT = """You are a document data extraction specialist.
Extract the requested fields from the provided document text.
Respond ONLY with a valid JSON object. No explanation, no markdown fences, no extra text.
If a field is not found in the document, use null for its value.
"""

ECHALLAN_PROMPT_TEMPLATE = """Extract the following fields from this eChallan document text:
- challan_number
- vehicle_number
- violation_date
- amount
- offence_description
- payment_status

Document text:
{text}

Return a JSON object with exactly these keys."""

NA_PERMISSION_PROMPT_TEMPLATE = """Extract the following fields from this NA Permission document text:
- survey_number
- land_area
- owner_name
- order_date
- authority_details

Document text:
{text}

Return a JSON object with exactly these keys."""


def extract_data(text: str, doc_type: str, file_name: str, max_retries: int = 3) -> dict:
    client = Groq()  # reads GROQ_API_KEY from environment automatically

    template = ECHALLAN_PROMPT_TEMPLATE if doc_type == "echallan" else NA_PERMISSION_PROMPT_TEMPLATE
    prompt = template.format(text=text[:6000])  # Groq's context is large but keep it tight

    last_error = None
    for attempt in range(1, max_retries + 1):
        raw_response = ""
        try:
            completion = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,       # deterministic output — critical for JSON extraction
                max_tokens=1024,
            )
            raw_response = completion.choices[0].message.content

            parsed = parse_llm_response(raw_response, doc_type)
            log_llm_call(doc_type, file_name, prompt, raw_response, parsed_ok=True)
            return parsed

        except (json.JSONDecodeError, ValueError) as e:
            last_error = str(e)
            log_llm_call(doc_type, file_name, prompt, raw_response,
                         parsed_ok=False, error_msg=f"Attempt {attempt}: {last_error}")
            if attempt < max_retries:
                prompt += f"\n\nPrevious attempt produced invalid JSON: {last_error}. Return valid JSON only."

    raise RuntimeError(f"Extraction failed after {max_retries} attempts. Last error: {last_error}")