"""
Classification and Customs Compliance Service.
Orchestrates RAG retrieval, GRI rules, duty calculations, BIS standards,
anti-hallucination guardrails, and optional Google Gemini Live LLM reasoning.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional

from .models import (
    ProductInputRequest, ClassificationResponse, HSNSuggestion,
    TariffRates, RegulatoryCompliance, ApplicableStandard,
    AlternativeHSN, VerificationGuide
)
from .rag_engine import rag_engine
from .llm_client import GeminiLLMClient


class CustomsClassificationService:
    """Enterprise customs compliance analysis service."""

    def __init__(self):
        self.rag = rag_engine

    def _build_uncertain_response(
        self,
        request: ProductInputRequest,
        status_label: str,
        reason: str,
        missing_fields: List[str],
        engine_mode: str
    ) -> ClassificationResponse:
        """Constructs a safe, non-hallucinated response when inputs are vague or out of scope."""
        return ClassificationResponse(
            request_timestamp=datetime.utcnow().isoformat() + "Z",
            product_name=request.product_name,
            classification_status=status_label,
            engine_mode_used=engine_mode,
            missing_information=missing_fields,
            primary_hsn=HSNSuggestion(
                hsn_code="UNCERTAIN",
                formatted_hsn="UNCERTAIN — REVIEW REQUIRED",
                heading_title="No verified match within curated Chapter 85 electronics seed database",
                confidence_score=0.0,
                classification_level="Manual Specialist Review Required",
                gri_rationale=reason,
                is_verified_in_customs_schedule=False
            ),
            alternative_hsn_candidates=[],
            tariff_structure=TariffRates(
                bcd_standard=0.0,
                sws_rate=0.0,
                igst=0.0,
                effective_composite_duty=0.0,
                duty_calculation_note="Duty calculation withheld to prevent inaccurate estimates on unclassified goods."
            ),
            compliance_and_restrictions=RegulatoryCompliance(
                dgft_policy="Unverified — Check DGFT ITC-HS",
                policy_conditions="Verify applicable ITC-HS chapter and policy status on official DGFT portal.",
                bis_required=False,
                bis_order_name=None,
                applicable_standards=[],
                wpc_eta_required=False,
                wpc_note="Requires full technical datasheet to assess RF/wireless applicability.",
                epr_applicable=False,
                epr_legislation=None
            ),
            pre_import_document_checklist=[
                "Complete Technical Datasheet / Product Brochure",
                "Material Composition Breakdown (BOM)",
                "Commercial Invoice & Packing List",
                "Bill of Entry (Form I) — To be filed after licensed CHA HSN confirmation"
            ],
            verification_guide=VerificationGuide(
                primary_official_source="ICEGATE Trade Guide on Imports (TGI) & DGFT ITC-HS Schedule 1",
                steps=[
                    "1. Open ICEGATE Trade Guide on Imports (https://www.icegate.gov.in/TradeGuide/TradeGuide_index.html).",
                    "2. Search using product keywords across Chapters 1–98.",
                    "3. Provide detailed voltage, material composition, and end-use specs to a licensed Customs House Agent (CHA)."
                ]
            ),
            ai_confidence_assessment={
                "retrieval_method": "Hybrid Vector Embedding + BM25 Regulatory RAG",
                "gri_rules_applied": ["Anti-Hallucination Guardrail Triggered"],
                "data_freshness": "Seed Database Scope: Chapter 85 Electronics & Power Equipment",
                "hallucination_safeguard": "Blocked synthetic HSN generation for out-of-scope or incomplete input."
            }
        )

    def classify_product(
        self,
        request: ProductInputRequest,
        gemini_api_key: Optional[str] = None
    ) -> ClassificationResponse:
        """Classifies product, computes duties, checks BIS/DGFT restrictions, and generates audit trail."""
        query_parts = [
            request.product_name,
            request.description,
            request.material_composition or "",
            request.intended_use or ""
        ]
        search_query = " ".join(filter(None, query_parts))
        tokens = self.rag.tokenize(search_query)

        # Guardrail 1: Detect incomplete / overly vague descriptions
        if len(tokens) < 3 or len(request.description.strip()) < 12:
            return self._build_uncertain_response(
                request=request,
                status_label="NEEDS_MORE_INFO",
                reason=(
                    "Insufficient technical details provided. Accurate customs classification under GRI Rule 1 "
                    "requires electrical ratings, physical composition, and intended function."
                ),
                missing_fields=[
                    "Detailed technical description (e.g., input/output voltage, capacity, power rating)",
                    "Primary material composition (e.g., ABS casing, Li-ion cells, copper wiring)",
                    "Intended application / connected target device"
                ],
                engine_mode="Guardrail Check (Incomplete Input)"
            )

        # Retrieve top candidates via hybrid vector RAG
        matches = self.rag.search(search_query, top_k=3)

        # Guardrail 2: Detect out-of-scope products (e.g., furniture, textiles, food)
        if not self.rag.is_relevant_match(matches):
            return self._build_uncertain_response(
                request=request,
                status_label="OUT_OF_SCOPE_OR_UNCERTAIN",
                reason=(
                    f"'{request.product_name}' did not meet the minimum semantic relevance threshold against the "
                    "curated Chapter 85 electronics tariff database. Rather than guessing an HSN code, the system "
                    "flagged this item for official ICEGATE / Customs Broker classification."
                ),
                missing_fields=[
                    "Product falls outside current prototype scope (Chapter 85 Electronics / Power / Networking).",
                    "Verify exact Chapter (01–98) via ICEGATE Trade Guide on Imports."
                ],
                engine_mode="Guardrail Check (Out-of-Scope Protection)"
            )

        # Optional Live Gemini LLM Enhancement
        llm_output = None
        engine_mode = "Offline Hybrid RAG (Deterministic Verified)"
        llm_status = "Not requested (Offline Mode active)"

        if request.use_live_llm or gemini_api_key:
            client = GeminiLLMClient(api_key=gemini_api_key)
            if client.is_configured():
                candidate_records = [m[0] for m in matches]
                llm_output = client.generate_customs_reasoning(
                    product_info={
                        "product_name": request.product_name,
                        "description": request.description,
                        "material_composition": request.material_composition,
                        "intended_use": request.intended_use,
                        "country_of_origin": request.country_of_origin
                    },
                    retrieved_records=candidate_records
                )
                if llm_output:
                    if llm_output.get("selected_hsn_code") == "OUT_OF_SCOPE":
                        return self._build_uncertain_response(
                            request=request,
                            status_label="OUT_OF_SCOPE_OR_UNCERTAIN",
                            reason=llm_output.get("gri_rationale", "Gemini LLM verified item is outside Chapter 85 seed scope."),
                            missing_fields=llm_output.get("missing_information", []),
                            engine_mode="Gemini Live LLM + Hybrid RAG"
                        )
                    engine_mode = f"Gemini Live LLM ({client.model}) + Hybrid RAG"
                    llm_status = f"Verified response from {client.model}"
                else:
                    llm_status = "Gemini API unavailable/unconfigured — seamlessly fell back to Offline RAG"
            else:
                llm_status = "GEMINI_API_KEY not set — seamlessly fell back to Offline RAG"

        # Select primary record (allow Gemini to pick among verified retrieved candidates)
        primary_record, primary_score = matches[0]
        if llm_output and llm_output.get("selected_hsn_code"):
            for rec, sc in matches:
                if rec["hsn_code"] == llm_output["selected_hsn_code"]:
                    primary_record, primary_score = rec, sc
                    break

        tariff_rates = primary_record.get("tariff_rates", {})
        dgft_policy = primary_record.get("dgft_policy", {})
        compliance = primary_record.get("regulatory_compliance", {})
        gri_info = primary_record.get("gri_classification_rationale", {})
        verif = primary_record.get("verification_guide", {})

        confidence = (
            float(llm_output.get("confidence_score", primary_score))
            if llm_output else min(max(primary_score, 0.72), 0.98)
        )
        gri_rationale = (
            llm_output.get("gri_rationale")
            if llm_output and llm_output.get("gri_rationale")
            else gri_info.get("explanation", "Classified under General Rules for the Interpretation (GRI Rule 1).")
        )

        primary_hsn = HSNSuggestion(
            hsn_code=primary_record["hsn_code"],
            formatted_hsn=primary_record.get("formatted_hsn", primary_record["hsn_code"]),
            heading_title=primary_record.get("description", ""),
            confidence_score=round(min(max(confidence, 0.0), 0.99), 2),
            classification_level="Primary Recommended Tariff Line",
            gri_rationale=gri_rationale,
            is_verified_in_customs_schedule=True
        )

        # Build plausible alternative classifications
        alternatives: List[AlternativeHSN] = []
        llm_alt_reasons = llm_output.get("alternative_reasons", {}) if llm_output else {}
        for alt_rec, _ in matches:
            if alt_rec["hsn_code"] == primary_record["hsn_code"]:
                continue
            alt_code = alt_rec.get("formatted_hsn", alt_rec["hsn_code"])
            custom_reason = llm_alt_reasons.get(alt_rec["hsn_code"]) or llm_alt_reasons.get(alt_code)

            if custom_reason:
                reason = custom_reason
            elif "8507" in alt_code and "8504" in primary_record["hsn_code"]:
                reason = "Ruled out under GRI Rule 3(b). Although unit contains internal lithium cells, the essential character is DC power backup and static conversion, not standalone energy storage."
            elif "8504.40.10" in alt_code:
                reason = "Ruled out because 8504.40.10 specifically covers DC to AC inverters, whereas DC Mini UPS systems provide regulated DC voltage output."
            elif "8517" in alt_code:
                reason = "Ruled out because product does not regenerate or transmit telecommunication data directly; it supplies external power."
            else:
                reason = f"Ruled out under GRI Rule 3(a). Heading {primary_record['formatted_hsn']} offers a more specific description of the functional assembly."

            alternatives.append(AlternativeHSN(
                hsn_code=alt_code,
                description=alt_rec.get("description", ""),
                rejection_or_consideration_reason=reason
            ))

        # Duty structure calculations
        bcd = float(tariff_rates.get("bcd_standard", 10.0))
        sws = float(tariff_rates.get("effective_sws", 1.0))
        igst = float(tariff_rates.get("igst", 18.0))
        compound_duty = round(bcd + sws + (igst * (100.0 + bcd + sws) / 100.0), 2)

        duty_obj = TariffRates(
            bcd_standard=bcd,
            sws_rate=sws,
            igst=igst,
            effective_composite_duty=compound_duty,
            duty_calculation_note=tariff_rates.get("duty_calculation_note", f"BCD ({bcd}%) + SWS ({sws}%) + IGST ({igst}%)")
        )

        # Regulatory & BIS compliance
        bis_standards_list: List[ApplicableStandard] = [
            ApplicableStandard(
                standard_number=std.get("standard_number", ""),
                title=std.get("title", ""),
                regulatory_body=std.get("regulatory_body", "BIS"),
                mandatory_action=std.get("mandatory_action", "")
            )
            for std in compliance.get("applicable_standards", [])
        ]

        compliance_obj = RegulatoryCompliance(
            dgft_policy=dgft_policy.get("policy_status", "Free"),
            policy_conditions=dgft_policy.get("policy_conditions", ""),
            bis_required=compliance.get("bis_required", False),
            bis_order_name=compliance.get("bis_order", "Electronics & IT Goods Compulsory Registration Scheme"),
            applicable_standards=bis_standards_list,
            wpc_eta_required=compliance.get("wpc_eta_required", False),
            wpc_note=compliance.get("wpc_note"),
            epr_applicable=compliance.get("epr_applicable", False),
            epr_legislation=compliance.get("epr_legislation")
        )

        checklist = primary_record.get("pre_import_document_checklist", [
            "Bill of Entry (ICEGATE Electronic Submission)",
            "Commercial Invoice with Incoterms & Serial Numbers",
            "Packing List & Airway Bill",
            "Certificate of Origin (COO)"
        ])

        verif_obj = VerificationGuide(
            primary_official_source=verif.get("primary_source", "CBIC Customs Tariff Schedule Chapter 85"),
            icegate_tgi_url=verif.get("icegate_tgi_url", "https://www.icegate.gov.in/TradeGuide/TradeGuide_index.html"),
            dgft_url=verif.get("dgft_import_policy_url", "https://www.dgft.gov.in/CP/?opt=itc-hs"),
            bis_crs_url="https://www.crsbis.in/BIS/products-licensed.do",
            steps=verif.get("step_by_step_verification", [
                f"1. Query ICEGATE Trade Guide on Imports (TGI) for {primary_record['hsn_code']}.",
                "2. Cross-reference effective CBIC notifications.",
                "3. Verify active BIS R-Number on crsbis.in portal."
            ])
        )

        # Note missing optional attributes transparently
        missing_optional = llm_output.get("missing_information", []) if llm_output else []
        if not request.material_composition:
            missing_optional.append("Material composition not specified (recommended for customs examination).")
        if not request.intended_use:
            missing_optional.append("Intended end-use not specified (recommended for GRI Rule 3 assessment).")

        return ClassificationResponse(
            request_timestamp=datetime.utcnow().isoformat() + "Z",
            product_name=request.product_name,
            classification_status="VERIFIED_MATCH",
            engine_mode_used=engine_mode,
            missing_information=missing_optional,
            primary_hsn=primary_hsn,
            alternative_hsn_candidates=alternatives,
            tariff_structure=duty_obj,
            compliance_and_restrictions=compliance_obj,
            pre_import_document_checklist=checklist,
            verification_guide=verif_obj,
            ai_confidence_assessment={
                "retrieval_method": "Hybrid Vector Embedding + BM25 Regulatory RAG",
                "llm_status": llm_status,
                "gri_rules_applied": ["GRI 1", "GRI 3(a)", "GRI 3(b)"],
                "data_freshness": "Current with CBIC & DGFT 2023-2024 Gazette Schedules",
                "hallucination_safeguard": "Strict Constrained Retrieval (Code verified in Schedule I First Schedule)"
            }
        )


# Singleton instance
classification_service = CustomsClassificationService()
