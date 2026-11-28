"""
Comprehensive unit and integration tests for  Import AI backend.
Tests RAG accuracy, duty calculations, anti-hallucination guardrails, FastAPI routes, and Gemini fallback.
"""

import asyncio
import os
import sys
import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app import (
    app, health_check, get_sample_presets, lookup_hsn,
    get_regulatory_sources, classify_product
)
from backend.rag_engine import rag_engine
from backend.classification_service import classification_service
from backend.models import ProductInputRequest


def test_rag_all_presets():
    """Verify all 4 core electronics categories resolve to exact 8-digit HSN codes."""
    cases = [
        ("Artifax Mini UPS uninterruptible power supply 12V router backup lithium battery", "85044090"),
        ("Standalone rechargeable lithium-ion battery pack 18650 cells with PCM protection", "85076000"),
        ("AX1800 Dual-Band Gigabit Wi-Fi 6 Router network switching apparatus 2.4GHz 5GHz", "85176290"),
        ("DC Power Male to Dual Male Splitter Patch Cable barrel jack connector 20AWG", "85444299"),
    ]
    for query, expected_hsn in cases:
        matches = rag_engine.search(query, top_k=2)
        assert len(matches) > 0, f"No matches returned for: {query}"
        top_record, score = matches[0]
        assert top_record["hsn_code"] == expected_hsn, f"Expected {expected_hsn}, got {top_record['hsn_code']}"
        assert rag_engine.is_relevant_match(matches), f"Relevance threshold failed for {expected_hsn} (score={score})"
        print(f"PASS: Preset query -> {top_record['formatted_hsn']} (score={score})")


def test_duty_math_and_compliance():
    """Verify compound duty math (30.98% for 8504.40.90) and BIS CRS mandates."""
    req = ProductInputRequest(
        product_name="Artifax Mini UPS for WiFi Routers",
        description="Uninterruptible DC power supply with integrated 7800mAh lithium-ion battery pack, auto-cut micro-controller circuit, 12V 2A output.",
        material_composition="ABS plastic enclosure, lithium-ion battery, circuit board",
        intended_use="Continuous 12V DC power backup for routers and modems during power cuts",
        country_of_origin="China"
    )
    res = classification_service.classify_product(req)
    assert res.classification_status == "VERIFIED_MATCH"
    assert res.primary_hsn.hsn_code == "85044090"
    assert res.tariff_structure.bcd_standard == 10.0
    assert res.tariff_structure.sws_rate == 1.0
    assert res.tariff_structure.igst == 18.0
    assert res.tariff_structure.effective_composite_duty == 30.98
    assert res.compliance_and_restrictions.bis_required is True
    assert len(res.compliance_and_restrictions.applicable_standards) >= 2
    assert len(res.pre_import_document_checklist) >= 8
    print("PASS: Compound duty math (30.98%) and BIS CRS mandates verified.")


def test_out_of_scope_guardrail():
    """Verify non-electronics items trigger OUT_OF_SCOPE_OR_UNCERTAIN instead of hallucinating HSN."""
    req = ProductInputRequest(
        product_name="Solid Oak Wooden Dining Chair",
        description="Handcrafted solid oak wood dining chair with cushioned fabric seat for residential furniture.",
        material_composition="Oak hardwood timber, polyester fabric",
        intended_use="Residential dining room seating furniture",
        country_of_origin="Vietnam"
    )
    res = classification_service.classify_product(req)
    assert res.classification_status == "OUT_OF_SCOPE_OR_UNCERTAIN"
    assert res.primary_hsn.is_verified_in_customs_schedule is False
    assert res.primary_hsn.hsn_code == "UNCERTAIN"
    assert res.tariff_structure.effective_composite_duty == 0.0
    print("PASS: Out-of-scope guardrail prevented HSN hallucination for wooden chair.")


def test_vague_input_guardrail():
    """Verify vague/short inputs trigger NEEDS_MORE_INFO."""
    req = ProductInputRequest(
        product_name="Box",
        description="Small item",
        country_of_origin="China"
    )
    res = classification_service.classify_product(req)
    assert res.classification_status == "NEEDS_MORE_INFO"
    assert len(res.missing_information) >= 2
    assert res.primary_hsn.is_verified_in_customs_schedule is False
    print("PASS: Vague input guardrail requested missing specs.")


def test_fastapi_endpoints():
    """Verify all FastAPI route handlers, OpenAPI schema, and graceful Gemini fallback."""
    schema = app.openapi()
    assert "/api/v1/classify" in schema["paths"]
    assert "/health" in schema["paths"]

    h = health_check()
    assert h.status == "healthy"
    assert h.knowledge_base_records == 6

    presets = get_sample_presets()
    assert len(presets) == 4

    hsn_rec = lookup_hsn("85044090")
    assert hsn_rec["formatted_hsn"] == "8504.40.90"

    sources = get_regulatory_sources()
    assert "CBIC" in sources["authorities"]

    # Test classify endpoint handler with use_live_llm=True and no key -> graceful offline fallback
    req = ProductInputRequest(
        product_name="Artifax Mini UPS",
        description="Uninterruptible DC power supply with 7800mAh lithium battery, 12V 2A output for router",
        use_live_llm=True
    )
    res = classify_product(req, x_gemini_api_key=None)
    assert res.primary_hsn.hsn_code == "85044090"
    assert res.classification_status == "VERIFIED_MATCH"
    print("PASS: FastAPI routes, OpenAPI schema & graceful Gemini fallback verified.")


if __name__ == "__main__":
    test_rag_all_presets()
    test_duty_math_and_compliance()
    test_out_of_scope_guardrail()
    test_vague_input_guardrail()
    test_fastapi_endpoints()
    print("\nALL TEST CASES PASSED SUCCESSFULLY!")
