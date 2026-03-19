import pytest
from src.schema_validator import parse_llm_response

def test_echallan_valid_json():
    raw = '{"challan_number": "CH001", "vehicle_number": "MH12AB1234", "violation_date": "2024-01-15", "amount": "500", "offence_description": "Speeding", "payment_status": "Unpaid"}'
    result = parse_llm_response(raw, "echallan")
    assert result["challan_number"] == "CH001"

def test_strips_markdown_fences():
    raw = '```json\n{"challan_number": "X"}\n```'
    result = parse_llm_response(raw, "echallan")
    assert result["challan_number"] == "X"

def test_invalid_json_raises():
    with pytest.raises(Exception):
        parse_llm_response("not json at all", "echallan")