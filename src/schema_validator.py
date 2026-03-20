from pydantic import BaseModel, Field
from typing import Optional, List
import json
import re


class EChallanData(BaseModel):
    sno: Optional[str] = Field(None)
    challan_number: Optional[str] = Field(None)
    vehicle_number: Optional[str] = Field(None)
    owner_name: Optional[str] = Field(None)
    violation_date: Optional[str] = Field(None)
    violation_time: Optional[str] = Field(None)
    place_of_violation: Optional[str] = Field(None)
    traffic_ps: Optional[str] = Field(None)
    offence_description: Optional[str] = Field(None)
    violation_fine_amt: Optional[str] = Field(None)
    fine_amount: Optional[str] = Field(None)
    user_charges: Optional[str] = Field(None)
    total_fine: Optional[str] = Field(None)
    total_amount: Optional[str] = Field(None)
    payment_status: Optional[str] = Field(None)


class EChallanList(BaseModel):
    vehicle_number: Optional[str] = Field(None)
    owner_name: Optional[str] = Field(None)
    records: List[EChallanData]


class NAPermissionData(BaseModel):
    survey_number: Optional[str] = Field(None)
    land_area: Optional[str] = Field(None)
    owner_name: Optional[str] = Field(None)
    order_date: Optional[str] = Field(None)
    authority_details: Optional[str] = Field(None)
    order_reference: Optional[str] = Field(None)
    purpose: Optional[str] = Field(None)


class NAPermissionList(BaseModel):
    records: List[NAPermissionData]


def parse_llm_response(raw_response: str, doc_type: str) -> list[dict]:
    cleaned = raw_response.strip()

    # Strip markdown fences
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)

    # Extract the JSON object in case there is surrounding text
    json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if json_match:
        cleaned = json_match.group()

    data = json.loads(cleaned)

    if doc_type == "echallan":
        validated = EChallanList(**data)
        result = []
        for r in validated.records:
            record = r.model_dump()
            # Inject top-level vehicle_number and owner_name into every
            # record that is missing them
            if not record.get("vehicle_number"):
                record["vehicle_number"] = validated.vehicle_number
            if not record.get("owner_name"):
                record["owner_name"] = validated.owner_name
            result.append(record)
        return result

    elif doc_type == "na_permission":
        validated = NAPermissionList(**data)
        return [r.model_dump() for r in validated.records]

    else:
        raise ValueError(f"Unknown doc_type: {doc_type}")