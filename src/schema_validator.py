from pydantic import BaseModel, Field
from typing import Optional
import json


class EChallanData(BaseModel):
    challan_number: Optional[str] = Field(None, description="Unique challan/receipt number")
    vehicle_number: Optional[str] = Field(None, description="Vehicle registration number")
    violation_date: Optional[str] = Field(None, description="Date of the violation, ISO format preferred")
    amount: Optional[str] = Field(None, description="Fine amount including currency")
    offence_description: Optional[str] = Field(None, description="Description of the traffic violation")
    payment_status: Optional[str] = Field(None, description="Paid / Unpaid / Pending")


class NAPermissionData(BaseModel):
    survey_number: Optional[str] = Field(None, description="Land survey number")
    land_area: Optional[str] = Field(None, description="Total land area with units")
    owner_name: Optional[str] = Field(None, description="Name of the land owner")
    order_date: Optional[str] = Field(None, description="Date of the NA permission order")
    authority_details: Optional[str] = Field(None, description="Name and designation of issuing authority")


def parse_llm_response(raw_response: str, doc_type: str) -> dict:
    """
    Parse and validate LLM JSON output.
    Raises ValueError if JSON is invalid or doesn't match schema.
    """
    # Strip markdown code fences the LLM might wrap the JSON in
    cleaned = raw_response.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first line (```json) and last line (```)
        cleaned = "\n".join(lines[1:-1])

    data = json.loads(cleaned)  # Raises json.JSONDecodeError if malformed

    if doc_type == "echallan":
        validated = EChallanData(**data)
    elif doc_type == "na_permission":
        validated = NAPermissionData(**data)
    else:
        raise ValueError(f"Unknown doc_type: {doc_type}")

    return validated.model_dump()