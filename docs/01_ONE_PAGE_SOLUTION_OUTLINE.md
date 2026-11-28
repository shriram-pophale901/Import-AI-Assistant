# —  IMPORT AI ASSISTANT
**Project:** Task A — Import AI Assistant  
**Target Audience:** Import Operations, Compliance Teams & Executive Leadership  

---

## 1. Executive Summary
** Import AI** is an intelligent customs classification and compliance assistant designed to slash manual research time for electronics import consignments from hours to seconds. Built specifically around the regulatory landscape of Indian imports (CBIC, DGFT, ICEGATE, and BIS), it automates 8-digit HSN determination, computes compound customs duties, flags mandatory quality control orders (QCO/CRS), and produces actionable pre-import documentation checklists.

---

## 2. Core Capabilities

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             IMPORT AI ENGINE                         │
├─────────────────────┬───────────────────────┬───────────────────────────────┤
│ 1. HSN Suggestions  │ 2. Duty Structure     │ 3. Restrictions & BIS Notes   │
│ • Primary 8-digit   │ • Basic Duty (BCD)    │ • DGFT Policy (Free/Restr.)   │
│   ITC-HS line       │ • SWS (10% of BCD)    │ • BIS CRS Mandatory Orders    │
│ • Alternative codes │ • IGST (18%)          │ • WPC / ETA & CPCB EPR Flags  │
│ • GRI 1 & 3(b) rule │ • Effective landing   │ • Foreign manufacturer        │
│   legal rationale   │   composite duty %    │   R-Number requirements       │
├─────────────────────┴───────────────────────┴───────────────────────────────┤
│ 4. Pre-Import Document Checklist    │ 5. How to Verify Guidance             │
│ • Bill of Entry, Invoice, COO       │ • Direct links to ICEGATE TGI         │
│ • UN 38.3 Lithium test reports      │ • DGFT ITC-HS & BIS CRS portals       │
│ • Downloadable compliance checklist │ • Step-by-step verification checklist │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. How a Staff Member Uses the Assistant (End-to-End Workflow)

```mermaid
sequenceDiagram
    autonumber
    actor Staff as Procurement / Import Staff
    participant UI as Streamlit Web Dashboard
    participant RAG as RAG Regulatory Engine
    participant Customs as CBIC & DGFT Tariff Schedules
    
    Staff->>UI: Enter Product Specs (e.g. Artifax Mini UPS, 12V 2A, Li-ion, China)
    UI->>RAG: Pass Normalized Spec Payload
    RAG->>Customs: Query Ch 85 Tariff Lines & Compulsory Standards (ChromaDB/BM25)
    Customs-->>RAG: Return Matched 8504.40.90, BCD 10%, IS 16242 Part 1
    RAG-->>UI: Output JSON (HSN, Duty Matrix, BIS Alerts, Checklist, ICEGATE Steps)
    UI-->>Staff: Visual Dashboard with HSN Badge, Landed Cost Simulator, Checklist
    Staff->>Staff: Confirm Supplier PO & Pre-Clearance with Customs Broker (CHA)
```

### Day-in-the-Life Scenario:
1. **Inputting New Inward Consignment:**  
   A procurement executive receives a factory specification sheet for the **Artifax Mini UPS** from an overseas supplier. Instead of scouring 500-page PDF tariff books, the staff member pastes the product description, material composition, and origin into  Import AI (or clicks the pre-loaded 1-click preset).
2. **Instant Classification & Legal Grounding:**  
   The assistant immediately suggests **HSN `8504.40.90`** (confidence: 96%) and applies **GRI Rule 3(b)** to explain why the product is classified as a static converter rather than a standalone lithium battery under `8507.60.00`.
3. **Duty Assessment & Landed Cost Simulation:**  
   The duty matrix displays `10% BCD + 1% SWS + 18% IGST = 30.98% effective duty`. The staff member enters the invoice CIF amount (e.g., ₹5,00,000) to view the exact customs outlay (₹1,54,900) for commercial margin calculations.
4. **Compliance & Risk Prevention:**  
   A prominent alert notifies the team that **BIS CRS (IS 16242 Part 1)** is mandatory and the internal battery must hold **IS 16046 Part 2** with a valid **UN 38.3 test report**. This prevents consignment detention at the port before shipping.
5. **Actionable Checklist & Audit Trail:**  
   The staff member downloads the pre-import checklist, verifies the active CBIC notification link on ICEGATE TGI, and forwards the dossier to the Customs House Agent (CHA).

---

## 4. Business Impact & ROI

- **Demurrage Elimination:** Eliminates port detention delays and customs query holds caused by missing BIS certificates or wrong tariff headings.
- **Margin Certainty:** Calculates accurate landed duty before confirming international supplier purchase orders.
- **Audit & Legal Protection:** Grounds every classification in statutory General Rules of Interpretation (GRI), insulating the company from retrospective customs penalties under Section 28 of the Customs Act, 1962.
