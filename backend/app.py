"""
FastAPI Application for Import AI Assistant.
Exposes REST endpoints for HSN classification, customs duties, BIS requirements, and verification audits.
"""

from fastapi import FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, Any, List, Optional

from .models import (
    ProductInputRequest, ClassificationResponse, HealthResponse
)
from .classification_service import classification_service
from .rag_engine import rag_engine
from .llm_client import GeminiLLMClient

app = FastAPI(
    title= "Import AI Assistant API",
    description="Automated AI-assisted import classification, customs duty computation, and regulatory compliance research engine.",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["General"])
def root():
    return {
        "service": " Import AI Assistant API",
        "version": "1.1.0",
        "status": "online",
        "documentation": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
def health_check():
    """Returns service health and knowledge base indexing status."""
    return HealthResponse(
        status="healthy",
        service=" Import AI Assistant API",
        version="1.1.0",
        knowledge_base_records=len(rag_engine.records),
        vector_store_type="In-Memory Hybrid Vector TF-IDF & Semantic Store",
        gemini_configured=GeminiLLMClient().is_configured()
    )


@app.post("/api/v1/classify", response_model=ClassificationResponse, tags=["Customs AI"])
def classify_product(
    request: ProductInputRequest,
    x_gemini_api_key: Optional[str] = Header(default=None, alias="X-Gemini-Api-Key")
):
    """
    Analyzes product specs, executes RAG retrieval over Indian Customs Tariff schedules,
    and returns HSN suggestions, duties, BIS CRS compliance, and pre-import checklist.
    """
    if not request.product_name or not request.description:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both 'product_name' and 'description' are mandatory fields for accurate customs classification."
        )
    try:
        return classification_service.classify_product(request, gemini_api_key=x_gemini_api_key)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Classification processing error: {str(e)}"
        )


@app.get("/api/v1/hsn/{code}", tags=["Tariff Lookup"])
def lookup_hsn(code: str):
    """Direct lookup of 8-digit HSN code in the regulatory database."""
    record = rag_engine.get_by_hsn(code)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"HSN code '{code}' not found in the indexed regulatory database."
        )
    return record


@app.get("/api/v1/sources", tags=["Compliance Knowledge"])
def get_regulatory_sources():
    """Returns official regulatory data sources, authorities, and version timestamps."""
    return {
        "authorities": ["CBIC", "DGFT", "ICEGATE", "BIS", "MeitY", "CPCB", "WCO"],
        "primary_schedules": [
            "First Schedule to the Customs Tariff Act, 1975 (Chapter 85)",
            "DGFT ITC-HS Schedule 1 (Import Policy 2023-2024)",
            "MeitY Compulsory Registration Scheme (CRS) Order 2021",
            "Battery Waste Management Rules 2022 & E-Waste Management Rules 2022"
        ],
        "indexed_records_count": len(rag_engine.records),
        "last_updated": "2024-02-01",
        "verification_guarantee": "Strictly grounded in official gazettes; zero synthetic HSN codes."
    }


@app.get("/api/v1/presets", tags=["Testing & Demos"])
def get_sample_presets() -> List[Dict[str, Any]]:
    """Returns standard pre-configured test products for 1-click evaluation."""
    return [
        {
            "id": "preset_mini_ups",
            "name": "Artifax Mini UPS for WiFi Routers",
            "product_name": "Artifax Mini UPS for WiFi Routers & Modems",
            "description": "Uninterruptible DC power supply with integrated 7800mAh lithium-ion battery pack, auto-cut micro-controller circuit, 12V 2A output, dual DC patch cables, fireproof ABS casing.",
            "material_composition": "Fire-retardant ABS enclosure, populated PCB, 3x 18650 Li-ion cells, copper DC wiring",
            "intended_use": "Uninterrupted DC power backup for optical network terminals (ONT) and Wi-Fi routers during home/office power outages",
            "country_of_origin": "China",
            "expected_hsn": "8504.40.90"
        },
        {
            "id": "preset_lithium_pack",
            "name": "Lithium-Ion Replacement Battery Pack",
            "product_name": "7.4V 2600mAh Rechargeable Lithium-ion Battery Pack",
            "description": "Standalone rechargeable lithium-ion battery pack with internal PCM protection board, JST connector, bare battery pack for hardware replacement.",
            "material_composition": "2x 18650 cylindrical Li-ion cells in series, nickel strips, PVC heat shrink wrap, protection circuit module (PCM)",
            "intended_use": "Replacement rechargeable battery power pack for portable electronics",
            "country_of_origin": "China",
            "expected_hsn": "8507.60.00"
        },
        {
            "id": "preset_wifi_router",
            "name": "Enterprise Gigabit Wi-Fi 6 Router",
            "product_name": "AX1800 Dual-Band Gigabit Wi-Fi 6 Router",
            "description": "Wireless network routing apparatus with 4 external high-gain antennas, 1 Gigabit WAN port, 4 Gigabit LAN ports, 802.11ax 2.4GHz & 5GHz dual-band wireless transmission.",
            "material_composition": "Plastic chassis, RF transceiver mainboard, heatsink, antennas, external 12V 1.5A power adapter",
            "intended_use": "Data transmission, reception, and packet routing in local area computer networks",
            "country_of_origin": "Vietnam",
            "expected_hsn": "8517.62.90"
        },
        {
            "id": "preset_dc_cable",
            "name": "DC Splitter Connection Cables (5.5 x 2.1mm)",
            "product_name": "DC Power Male to Dual Male Splitter Patch Cable",
            "description": "Molded low-voltage DC power interconnection cables with 5.5mm x 2.1mm barrel jacks, 20AWG copper wire, 30cm length.",
            "material_composition": "Copper stranded conductors, PVC insulation, nickel-plated barrel connectors",
            "intended_use": "Interconnection cable for distributing 12V DC power from a Mini UPS to both modem and router simultaneously",
            "country_of_origin": "China",
            "expected_hsn": "8544.42.99"
        }
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=True)
