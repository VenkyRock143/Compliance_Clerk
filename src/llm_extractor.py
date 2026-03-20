import json
import re
from groq import Groq
from src.schema_validator import parse_llm_response
from src.audit_logger import log_llm_call
from dotenv import load_dotenv

load_dotenv()

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert data extraction AI specialized in reading 
messy, garbled text extracted from PDF documents.

The text you receive may have:
- Words split across lines
- Fields mixed together  
- Inconsistent spacing and formatting
- Numbers and labels jumbled together

Your job is to carefully reconstruct the original records from this messy text
and return clean structured JSON. Use your full reasoning ability to figure out
what each value is, even when the formatting is broken.

ALWAYS return ONLY a valid JSON object. No explanation. No markdown. No extra text."""


ECHALLAN_PROMPT_TEMPLATE = """The text below is extracted from a Telangana Traffic Police
eChallan status document. Extract every field exactly as it appears.

The document header contains Vehicle Number and Owner Name — these apply to ALL records.
The table contains one challan per row.

Extract these header fields:
- vehicle_number: vehicle registration number (e.g. TS02EM9222)
- owner_name: owner full name (e.g. SHARADHA BALUSANI)

Extract these fields for EVERY challan record without exception:
- sno: serial number (1, 2, 3 ...)
- challan_number: long challan ID starting with JGL (e.g. JGL94IT224767947)
- violation_date: date in YYYY-MM-DD format
- violation_time: time (e.g. 10:24)
- place_of_violation: route or place (e.g. CNL TO NBS, RDO TO OBS)
- traffic_ps: police station name (e.g. Jagtial Tr PS)
- offence_description: full offence text including all violations comma separated
- violation_fine_amt: sum of individual offence fine amounts before charges
- fine_amount: fine amount before user charges
- user_charges: user charges (usually 35)
- total_fine: total fine after charges
- total_amount: final total amount
- payment_status: Paid or Unpaid — default to Unpaid if not mentioned

RAW DOCUMENT TEXT:
{text}

There are exactly {expected_count} challan records. Extract ALL of them.

Return this exact JSON structure:
{{
  "vehicle_number": "...",
  "owner_name": "...",
  "records": [
    {{
      "sno": "1",
      "challan_number": "...",
      "violation_date": "...",
      "violation_time": "...",
      "place_of_violation": "...",
      "traffic_ps": "...",
      "offence_description": "...",
      "violation_fine_amt": "...",
      "fine_amount": "...",
      "user_charges": "...",
      "total_fine": "...",
      "total_amount": "...",
      "payment_status": "..."
    }}
  ]
}}

CRITICAL RULES:
- Every record MUST have all 13 fields — never omit any field from any record
- Use null only if the value truly does not exist in the document
- Do NOT merge multiple records into one
- The grand total line is NOT a record — skip it
- Return ONLY the JSON, nothing else"""


NA_PERMISSION_PROMPT_TEMPLATE = """The text below is extracted from a Non-Agricultural (NA)
Land Permission document from India. It may contain one or many permission records.

The text may be messy due to PDF extraction. Use your intelligence to reconstruct
every record correctly.

Extract these fields for every record:
- survey_number: land survey or hissa number (e.g. Survey No. 142/B, Hissa No. 3)
- land_area: total area with units (e.g. 2.5 Hectares, 6.17 Acres)
- owner_name: name of the land owner
- order_date: date of the NA permission order in YYYY-MM-DD if possible
- authority_details: issuing authority name and full designation
- order_reference: order or reference number if present
- purpose: stated purpose of the NA permission

RAW DOCUMENT TEXT:
{text}

Return this exact JSON structure:
{{
  "records": [
    {{
      "survey_number": "...",
      "land_area": "...",
      "owner_name": "...",
      "order_date": "...",
      "authority_details": "...",
      "order_reference": "...",
      "purpose": "..."
    }}
  ]
}}

CRITICAL RULES:
- Extract ALL records — do not skip any
- Every record MUST have all 7 fields — use null if a field is not found
- Return ONLY the JSON, nothing else"""


def extract_data(text: str, doc_type: str, file_name: str, max_retries: int = 3) -> list[dict]:
    client = Groq()

    if doc_type == "echallan":
        expected = len(re.findall(r"JGL[0-9A-Z]{10,}", text))
        prompt = ECHALLAN_PROMPT_TEMPLATE.format(
            text=text[:12000],
            expected_count=expected if expected > 0 else "all"
        )
    else:
        prompt = NA_PERMISSION_PROMPT_TEMPLATE.format(text=text[:12000])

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
                temperature=0.0,
                max_tokens=8192,
            )
            raw_response = completion.choices[0].message.content

            cleaned = raw_response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```[a-z]*\n?", "", cleaned)
                cleaned = re.sub(r"\n?```$", "", cleaned)

            parsed_list = parse_llm_response(cleaned, doc_type)

            # Warn if fewer records than expected were extracted
            if doc_type == "echallan" and expected > 0 and len(parsed_list) < expected:
                raise ValueError(
                    f"Expected {expected} records but only got {len(parsed_list)}. "
                    f"Retrying to get all records."
                )

            print(f"      LLM extracted {len(parsed_list)} record(s)")
            log_llm_call(doc_type, file_name, prompt, raw_response, parsed_ok=True)
            return parsed_list

        except (json.JSONDecodeError, ValueError) as e:
            last_error = str(e)
            log_llm_call(
                doc_type, file_name, prompt, raw_response,
                parsed_ok=False, error_msg=f"Attempt {attempt}: {last_error}"
            )
            if attempt < max_retries:
                prompt += (
                    f"\n\nYour previous response had this problem: {last_error}"
                    f"\nFix it and return ONLY valid JSON with ALL {expected if doc_type == 'echallan' else ''} records."
                )

    raise RuntimeError(
        f"Extraction failed after {max_retries} attempts. Last error: {last_error}"
    )