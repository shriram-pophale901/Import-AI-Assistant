"""
Data models and schemas for  Import AI Assistant.
Validates requests, classifications, duties, compliance notes, guardrails, and verification guides.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ProductInputRequest(BaseModel):
    product_name: str = Field(..., description="Commercial or technical name of the product", example="Artifax Mini UPS for WiFi Routers")
    description: str = Field(..., description="Detailed technical description and specifications", example="Uninterruptible DC power supply with integrated 7800mAh lithium battery, 12V 2A output, auto-switchover")
    material_composition: Optional[str] = Field(None, description="Physical materials (e.g. ABS casing, PCB, Li-ion cells)", example="Fire-retardant ABS enclosure, populated circuit board, 3x 18650 Li-ion cells")
    intended_use: Optional[str] = Field(None, description="Primary function and connected devices", example="Continuous 12V DC power backup for optical network terminals (ONT) and Wi-Fi routers during grid power cuts")
    country_of_origin: Optional[str] = Field("China", description="Country where the goods were manufactured or shipped from", example="China")
    use_live_llm: bool = Field(False, description="Enable Google Gemini Live LLM reasoning over retrieved RAG context")


class ApplicableStandard(BaseModel):
    standard_number: str = Field(..., example="IS 16242 (Part 1):2014")
    title: str = Field(..., example="Uninterruptible Power Systems (UPS) Part 1: Safety Requirements")
    regulatory_body: str = Field("BIS", example="Bureau of Indian Standards (BIS)")
    mandatory_action: str = Field(..., example="Valid BIS R-Number must be embossed on product rating plate")


class RegulatoryCompliance(BaseModel):
    dgft_policy: str = Field(..., example="Free")
    policy_conditions: str = Field(..., example="Import permitted freely subject to mandatory BIS CRS registration")
    bis_required: bool = Field(..., example=True)
    bis_order_name: Optional[str] = Field(None, example="Electronics & IT Goods Compulsory Registration Order")
    applicable_standards: List[ApplicableStandard] = Field(default_factory=list)
    wpc_eta_required: bool = Field(False, example=False)
    wpc_note: Optional[str] = None
    epr_applicable: bool = Field(False, example=True)
    epr_legislation: Optional[str] = Field(None, example="E-Waste Management Rules & Battery Waste Management Rules 2022")


class TariffRates(BaseModel):
    bcd_standard: float = Field(..., description="Basic Customs Duty percentage", example=10.0)
    sws_rate: float = Field(..., description="Social Welfare Surcharge rate (usually 10% of BCD)", example=1.0)
    igst: float = Field(..., description="Integrated GST percentage", example=18.0)
    effective_composite_duty: float = Field(..., description="Calculated composite landing duty %", example=30.98)
    duty_calculation_note: str = Field(..., example="BCD (10%) + SWS (1%) + IGST (18% on Assessable Value + BCD + SWS) = 30.98%")


class HSNSuggestion(BaseModel):
    hsn_code: str = Field(..., example="8504.40.90")
    formatted_hsn: str = Field(..., example="8504.40.90")
    heading_title: str = Field(..., example="Electrical static converters - Other (UPS systems <= 1.5 kVA)")
    confidence_score: float = Field(..., ge=0.0, le=1.0, example=0.96)
    classification_level: str = Field("Primary Recommendation", example="Primary Recommendation")
    gri_rationale: str = Field(..., description="Justification grounded in General Rules for Interpretation", example="GRI Rule 1 & Rule 3(b) - Essential character is power static conversion")
    is_verified_in_customs_schedule: bool = Field(True, example=True)


class AlternativeHSN(BaseModel):
    hsn_code: str = Field(..., example="8507.60.00")
    description: str = Field(..., example="Lithium-ion accumulators")
    rejection_or_consideration_reason: str = Field(..., example="Ruled out under GRI 3(b) because the composite unit is designed for power supply, not standalone energy storage.")


class VerificationGuide(BaseModel):
    primary_official_source: str = Field(..., example="CBIC Customs Tariff Schedule Chapter 85 & DGFT ITC-HS 2023")
    icegate_tgi_url: str = Field("https://www.icegate.gov.in/TradeGuide/TradeGuide_index.html")
    dgft_url: str = Field("https://www.dgft.gov.in/CP/?opt=itc-hs")
    bis_crs_url: str = Field("https://www.crsbis.in/BIS/products-licensed.do")
    steps: List[str] = Field(default_factory=list)


class ClassificationResponse(BaseModel):
    request_timestamp: str
    product_name: str
    classification_status: str = Field(
        "VERIFIED_MATCH",
        description="VERIFIED_MATCH | OUT_OF_SCOPE_OR_UNCERTAIN | NEEDS_MORE_INFO"
    )
    engine_mode_used: str = Field("Offline Hybrid RAG", description="Active classification engine mode")
    missing_information: List[str] = Field(default_factory=list)
    primary_hsn: HSNSuggestion
    alternative_hsn_candidates: List[AlternativeHSN] = Field(default_factory=list)
    tariff_structure: TariffRates
    compliance_and_restrictions: RegulatoryCompliance
    pre_import_document_checklist: List[str]
    verification_guide: VerificationGuide
    ai_confidence_assessment: Dict[str, Any]
    legal_disclaimer: str = Field(
        "AI-assisted preliminary research based on Indian Customs Tariff Act 1975, DGFT ITC-HS, and CBIC notifications. "
        "Final classification must be validated by a licensed Customs Broker or ICEGATE certified agent."
    )


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = " Import AI Assistant API"
    version: str = "1.1.0"
    knowledge_base_records: int
    vector_store_type: str
    gemini_configured: bool = False
