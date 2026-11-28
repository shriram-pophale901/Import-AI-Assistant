"""
Google Gemini Live LLM Integration for  Import AI.
Uses httpx directly against the official Gemini REST API with strict JSON schema output
and constrained RAG grounding to prevent HSN hallucination.
"""

import json
import os
from typing import Dict, Any, List, Optional
import httpx
from dotenv import load_dotenv

load_dotenv()


class GeminiLLMClient:
    """Lightweight, dependency-safe Google Gemini REST API client."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        self.model = (model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")).strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def generate_customs_reasoning(
        self,
        product_info: Dict[str, Any],
        retrieved_records: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Calls Google Gemini to perform GRI legal reasoning and tailor compliance notes
        strictly constrained to the retrieved tariff records.
        Returns parsed JSON dict or None if unavailable/error.
        """
        if not self.is_configured() or not retrieved_records:
            return None

        allowed_codes = [r["hsn_code"] for r in retrieved_records]
        context_summary = [
            {
                "hsn_code": r["hsn_code"],
                "formatted_hsn": r["formatted_hsn"],
                "description": r["description"],
                "gri_note": r.get("gri_classification_rationale", {}).get("explanation", ""),
                "dgft_policy": r.get("dgft_policy", {}).get("policy_status", "Free"),
                "bis_standards": [
                    s.get("standard_number") for s in r.get("regulatory_compliance", {}).get("applicable_standards", [])
                ]
            }
            for r in retrieved_records
        ]

        system_instruction = (
            "You are a Senior Indian Customs Classification Architect specializing in Chapter 85 "
            "of the Customs Tariff Act, 1975 and DGFT ITC-HS Import Policy. "
            "Evaluate the product strictly using ONLY the provided VERIFIED_CONTEXT records. "
            f"You MUST choose selected_hsn_code strictly from {allowed_codes} OR return 'OUT_OF_SCOPE' "
            "if none of the verified records reasonably describe the product. "
            "NEVER invent an HSN code. Return strictly valid JSON with keys: "
            "selected_hsn_code (string), confidence_score (float 0.0-1.0), "
            "gri_rationale (string citing GRI Rule 1 / 3(a) / 3(b)), "
            "missing_information (list of strings), "
            "alternative_reasons (object mapping alternative hsn_code to short rejection reason)."
        )

        user_prompt = json.dumps({
            "PRODUCT_INPUT": product_info,
            "VERIFIED_CONTEXT": context_summary
        }, indent=2)

        payload = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json"
            }
        }

        url = f"{self.BASE_URL}/{self.model}:generateContent?key={self.api_key}"
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()

            text_out = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            if not text_out:
                return None

            parsed = json.loads(text_out)
            selected = str(parsed.get("selected_hsn_code", "")).replace(".", "").strip()
            if selected != "OUT_OF_SCOPE" and selected not in allowed_codes:
                # Anti-hallucination hard block
                return None

            parsed["selected_hsn_code"] = selected
            return parsed
        except Exception:
            return None
