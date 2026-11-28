# PROMPT DESIGN PORTFOLIO —  IMPORT AI ASSISTANT
**Project:** Import AI Assistant

---

## 1. Prompt Engineering Strategy

In customs compliance, probabilistic or free-form LLM outputs are dangerous. A hallucinated tariff code can lead to customs seizures, 100% penalties, or consignment rejection at Indian ports.

Our prompt engineering methodology enforces four non-negotiable principles:
1. **Strict Persona & Domain Priming:** The LLM acts strictly as a Senior Indian Customs & DGFT Regulatory Architect.
2. **Context-Grounded Constrained Generation (RAG):** The model is fed verified legal tariff texts and is forbidden from generating any HSN code not present in the supplied context.
3. **Statutory Legal Reasoning:** The LLM must explicitly cite the **General Rules for the Interpretation of Customs Tariff (GRI Rule 1, 3(a), or 3(b))** for its recommendations.
4. **Deterministic Structured JSON Output:** Enforces strict Pydantic JSON schemas with zero conversational filler or Markdown formatting issues.

---

## 2. Production Prompts & Expected Outputs

### PROMPT 1: Product Classification & GRI Disambiguation Engine
*Purpose: Takes raw product specifications, resolves composite component conflicts (e.g. UPS vs. internal battery), and assigns the primary 8-digit ITC-HS code with legal justification.*

#### System Prompt:
```
You are a Senior Indian Customs Classification Expert specializing in Chapter 84 and 85 of the First Schedule to the Customs Tariff Act, 1975.
Your task is to analyze product specifications and classify the item into an accurate 8-digit ITC-HS code.
You must adhere strictly to the General Rules for the Interpretation (GRI) of the Import Tariff:
- GRI 1: Heading terms and Chapter Notes.
- GRI 3(a): Most specific description over general.
- GRI 3(b): For composite goods, identify the component providing essential character.
You are strictly forbidden from inventing HSN codes. You must only select from the provided verified tariff context.
Return your response strictly in the specified JSON schema.
```

#### User Prompt:
```
Analyze the following imported product and determine its primary 8-digit ITC-HS classification:

[PRODUCT INFORMATION]
Product Name: Artifax Mini UPS for WiFi Routers & Modems
Technical Description: Uninterruptible DC power supply with integrated 7800mAh rechargeable lithium-ion battery pack, auto-cut micro-controller circuit, 12V 2A output, dual DC patch cables, fireproof ABS casing.
Material Composition: ABS plastic enclosure, populated circuit board, 3x 18650 Li-ion cells.
Intended Function: Continuous 12V DC power backup for optical network terminals (ONT) and Wi-Fi routers during mains grid failure.
Country of Origin: China

[VERIFIED REGULATORY CONTEXT CHUNKS]
- Heading 8504.40.90: Electrical static converters - Other (including UPS systems of rating not exceeding 1.5 kVA, DC Mini UPS, switch-mode power supplies).
- Heading 8507.60.00: Electric accumulators - Lithium-ion (cells, battery packs, power banks).
- Heading 8504.40.10: Electrical static converters - Electric inverters.
```

#### Expected JSON Output:
```json
{
  "product_name": "Artifax Mini UPS for WiFi Routers & Modems",
  "primary_hsn": {
    "hsn_code": "85044090",
    "formatted_hsn": "8504.40.90",
    "heading_title": "Electrical static converters - Other (including UPS systems of rating not exceeding 1.5 kVA, DC Mini UPS)",
    "confidence_score": 0.96,
    "gri_legal_rationale": "Classified under GRI Rule 1 and Rule 3(b). The device is a composite product containing both a static power converter circuit and internal lithium-ion accumulator cells. Under GRI Rule 3(b), composite goods are classified by the component that imparts their essential character. The essential character is uninterruptible DC power conversion and regulation (Heading 8504), not standalone chemical energy storage (Heading 8507)."
  },
  "alternative_candidates": [
    {
      "hsn_code": "8507.60.00",
      "heading_title": "Electric accumulators - Lithium-ion",
      "reason_ruled_out": "Ruled out under GRI 3(b). Heading 8507 applies to bare cells or standalone replacement battery packs. Because this product has integrated voltage conversion and auto-cut circuitry designed to power external equipment, 8504 takes precedence."
    },
    {
      "hsn_code": "8504.40.10",
      "heading_title": "Electric inverters",
      "reason_ruled_out": "Ruled out because inverters convert DC to AC mains voltage, whereas the Mini UPS provides regulated low-voltage DC output."
    }
  ]
}
```

---

### PROMPT 2: Customs Duty & Statutory Compliance Extraction
*Purpose: Takes the confirmed 8-digit HSN code and origin country, calculates compound landing duties, and flags mandatory BIS CRS and DGFT policy restrictions.*

#### System Prompt:
```
You are an Indian Customs Compliance & Indirect Tax Specialist.
Given an 8-digit ITC-HS code and product context, extract and calculate:
1. Basic Customs Duty (BCD %)
2. Social Welfare Surcharge (SWS = 10% of BCD)
3. Integrated Goods and Services Tax (IGST %)
4. Effective Compound Landing Duty %: BCD + SWS + IGST on (Assessable Value + BCD + SWS)
5. DGFT Import Policy Status (Free, Restricted, Prohibited)
6. Mandatory Bureau of Indian Standards (BIS) Compulsory Registration Scheme (CRS) requirements.
Only use verified statutory data. Output strictly valid JSON.
```

#### User Prompt:
```
Extract customs duty rates, DGFT import policy, and BIS CRS compliance for:
HSN Code: 8504.40.90 (Static Converters / UPS systems <= 1.5 kVA)
Product: Artifax Mini UPS with internal lithium-ion battery
Country of Origin: China
```

#### Expected JSON Output:
```json
{
  "hsn_code": "8504.40.90",
  "customs_duty_structure": {
    "basic_customs_duty_pct": 10.0,
    "social_welfare_surcharge_pct": 1.0,
    "igst_pct": 18.0,
    "effective_composite_duty_pct": 30.98,
    "formula_breakdown": "BCD (10.0%) + SWS (1.0% = 10% of BCD) + IGST (18.0% applied on CIF + BCD + SWS)"
  },
  "dgft_import_policy": {
    "policy_status": "Free",
    "policy_condition": "Import is permitted freely without an individual DGFT import licence, subject to meeting mandatory domestic quality control orders."
  },
  "regulatory_compliance_mandates": {
    "bis_crs_mandatory": true,
    "notified_order": "Electronics and Information Technology Goods (Requirement for Compulsory Registration) Order, 2021",
    "applicable_indian_standards": [
      {
        "standard_code": "IS 16242 (Part 1):2014",
        "standard_title": "Uninterruptible Power Systems (UPS) - General and Safety Requirements",
        "enforcement_action": "Foreign manufacturing plant must possess active BIS CRS Registration with R-Number embossed on rating label."
      },
      {
        "standard_code": "IS 16046 (Part 2):2018",
        "standard_title": "Secondary Cells and Batteries Containing Alkaline or Other Non-Acid Electrolytes - Portable Lithium Systems",
        "enforcement_action": "Internal lithium cells must carry independent BIS registration."
      }
    ],
    "wpc_eta_required": false,
    "wpc_rationale": "Device does not incorporate an active radio frequency transmitter.",
    "cpcb_epr_applicable": true,
    "cpcb_legislation": "Battery Waste Management Rules, 2022 & E-Waste Management Rules, 2022"
  }
}
```

---

### PROMPT 3: Pre-Import Document Checklist & Regulatory Verification Engine
*Purpose: Compiles a legally grounded document package checklist for customs clearance and provides an actionable, link-supported verification trail for staff.*

#### System Prompt:
```
You are a Customs Clearing & Freight Forwarding Operations Manager in India.
Your task is to compile a mandatory pre-import document checklist and an audit verification procedure for an imported electronics consignment.
Ensure documents cover commercial requirements, statutory quality orders (BIS), battery transport safety, and electronic customs filing via ICEGATE.
Output strictly valid JSON.
```

#### User Prompt:
```
Generate pre-import document requirements and verification audit instructions for:
Product: Artifax Mini UPS (HSN 8504.40.90) with lithium-ion battery cells
Import Port: Nhava Sheva (INNSA) / Air Cargo Complex Delhi (INDEL)
```

#### Expected JSON Output:
```json
{
  "hsn_code": "8504.40.90",
  "pre_import_document_checklist": [
    {
      "document_name": "Bill of Entry (Form I)",
      "issuing_authority": "Customs Broker / Importer via ICEGATE portal",
      "criticality": "Mandatory",
      "purpose": "Statutory electronic declaration of goods under Section 46 of Customs Act, 1962."
    },
    {
      "document_name": "Commercial Invoice",
      "issuing_authority": "Overseas Manufacturer / Exporter",
      "criticality": "Mandatory",
      "purpose": "Itemized commercial valuation, incoterms, serial numbers, and unit prices."
    },
    {
      "document_name": "Packing List",
      "issuing_authority": "Overseas Manufacturer / Exporter",
      "criticality": "Mandatory",
      "purpose": "Carton-by-carton gross/net weights, dimensions, and shipping marks."
    },
    {
      "document_name": "Airway Bill (AWB) / Bill of Lading (BL)",
      "issuing_authority": "Freight Forwarder / Carrier Line",
      "criticality": "Mandatory",
      "purpose": "Proof of carriage and title to goods."
    },
    {
      "document_name": "Certificate of Origin (Non-Preferential or Preferential)",
      "issuing_authority": "Chamber of Commerce in Country of Export",
      "criticality": "Mandatory",
      "purpose": "Verifies geographical origin to prevent anti-dumping circumvention."
    },
    {
      "document_name": "BIS CRS Registration Certificate (R-Number)",
      "issuing_authority": "Bureau of Indian Standards (BIS)",
      "criticality": "Mandatory",
      "purpose": "Proves product safety compliance under IS 16242 (Part 1):2014."
    },
    {
      "document_name": "UN 38.3 Lithium Battery Safety Transport Test Summary",
      "issuing_authority": "ISO/IEC 17025 Accredited Battery Testing Laboratory",
      "criticality": "Mandatory",
      "purpose": "Verifies lithium battery transport safety (altitude, thermal, vibration, shock testing)."
    },
    {
      "document_name": "CPCB EPR Importer Registration Certificate",
      "issuing_authority": "Central Pollution Control Board (CPCB)",
      "criticality": "Mandatory",
      "purpose": "Extended Producer Responsibility authorization for battery & electronic waste."
    }
  ],
  "step_by_step_verification_guide": [
    "Step 1: Open the official ICEGATE Trade Guide on Imports (https://www.icegate.gov.in/TradeGuide/TradeGuide_index.html).",
    "Step 2: Enter 8-digit ITC-HS Code '85044090' and Country of Export.",
    "Step 3: Cross-check the current Basic Customs Duty (BCD) notification to verify that 10% standard tariff is effective.",
    "Step 4: Check the Compulsory Compliance Requirements (CCR) window on ICEGATE to ensure no new MeitY or DGFT quality orders were issued.",
    "Step 5: Verify the supplier's BIS R-Number on the official BIS CRS portal (https://www.crsbis.in) to confirm active status.",
    "Step 6: Confirm that the product rating plate and packaging artwork bear the official BIS Standard Mark with the exact R-number before dispatch."
  ]
}
```
