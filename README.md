# Import AI Assistant
### AI-Assisted Customs Classification, Duty Computation & Compliance Research Engine
**Project:**  — Import AI Assistant  

---

## 📌 Executive Overview

** Import AI** is an AI-powered customs classification and compliance assistant engineered to reduce manual research effort for electronics import consignments.

Built around the regulatory frameworks of **DGFT**, **CBIC (Customs Tariff Act, 1975)**, **ICEGATE**, and **BIS (Bureau of Indian Standards)**, the system accepts product specifications and generates:
1. **8-Digit HSN Suggestions** with legal justifications based on the General Rules of Interpretation (GRI).
2. **Compound Customs Duty Breakdown** (BCD, SWS, IGST, and effective landing duty + Landed Cost Simulator).
3. **Regulatory Restrictions & Quality Orders** (DGFT Import Policy, BIS Compulsory Registration Scheme, WPC, EPR).
4. **Pre-Import Document Checklist** (Bill of Entry, COO, BIS R-Numbers, UN 38.3 Lithium Battery Safety reports).
5. **Actionable Verification Trail** with direct links to official Indian customs portals.
6. **Anti-Hallucination Guardrails** that block synthetic HSN guesses for out-of-scope or incomplete inputs.

---

## 🏛️ System Architecture

```
[Employee / Compliance Officer]
             │
             ▼
[Streamlit Interactive Web Dashboard] (Port 8501)
  ├── 1-Click Evaluation Presets (Artifax Mini UPS, Router, Li-Ion Pack, Cables, Guardrail Test)
  ├── Google Gemini Live LLM Toggle + Optional API Key Input
  ├── Landed Cost Calculator Simulator
  └── Interactive Pre-Import Checklist & Export
             │
             ▼ (HTTP / REST API with Automatic In-Process Fallback)
[FastAPI Backend Orchestrator] (Port 8000 / 8001)
  ├── Pydantic v2 Type Safety & Schema Validation
  ├── General Rules for Interpretation (GRI 1 & 3b) Reasoning Engine
  ├── Optional Google Gemini REST Client (gemini-2.5-flash)
  └── Hybrid Normalized TF-IDF Vector & Keyword RAG Engine
             │
             ▼
[Curated Regulatory Knowledge Base (Ch 85)]
  ├── CBIC First Schedule to Customs Tariff Act, 1975 (Chapter 85)
  ├── DGFT ITC-HS Schedule 1 Import Policy 2023-2024
  └── BIS Electronics & IT Goods Compulsory Registration Scheme (CRS)
```

---

## 📁 Repository & Deliverables Layout

```
d:\Truview_Assesment\
├── AI Intern Assignment.pdf            # Official Assignment Brief
├── TASK_A_MASTER_TRACKING_SHEET.md     # Project Execution & Quality Tracking Sheet
├── README.md                           # Main Architecture & Quickstart Guide
├── requirements.txt                    # Python Dependencies
├── .env.example                        # Optional Google Gemini API Key Template
├── .gitignore                          # Secret & Cache Exclusions
│
├── docs/                               # FORMAL ASSIGNMENT DELIVERABLES
│   ├── 01_ONE_PAGE_SOLUTION_OUTLINE.md # Deliverable 1: Features & Staff Workflow
│   ├── 02_DATA_PLAN.md                 # Deliverable 2: Sources, Chunking & Freshness Lifecycle
│   ├── 03_BUILD_PLAN.md                # Deliverable 3: Stack Justification & Architecture
│   └── 04_PROMPT_DESIGN.md             # Deliverable 5: 3 Production Prompts & JSON Schemas
│
├── data/                               # CURATED REGULATORY DATASET (CH 85)
│   ├── regulatory_database.json        # Structured Tariff Lines, Duties, BIS & DGFT Policies
│   ├── customs_tariff_ch85_notes.md    # Statutory GRI 1-6 Rules & Chapter 85 Legal Notes
│   └── bis_crs_electronics_mandate.json# Notified Indian Standards under MeitY CRO Orders
│
├── backend/                            # FASTAPI BACKEND SERVICE
│   ├── app.py                          # REST API Endpoints (/classify, /health, /sources, /presets)
│   ├── classification_service.py       # Customs Business Logic, Duty Math, Guardrails & GRI Rules
│   ├── llm_client.py                   # Google Gemini REST API Client (with Offline Fallback)
│   ├── rag_engine.py                   # In-Memory Hybrid Semantic & Keyword RAG Engine
│   └── models.py                       # Pydantic v2 Request & Response Schemas
│
├── frontend/                           # STREAMLIT WEB APPLICATION
│   └── streamlit_app.py                # Executive Dashboard with Presets & Gemini Toggle
│
├── screenshots/                        # VERIFIED LIVE UI & API SCREENSHOTS
│   ├── 01_hsn_classification.png       # Recommended HSN 8504.40.90 & GRI Rationale
│   ├── 02_duty_calculator.png          # 30.98% Compound Duty & Landed Cost Simulator
│   ├── 03_bis_compliance.png           # Mandatory BIS CRS Alerts (IS 16242 & IS 16046)
│   ├── 04_guardrail_out_of_scope.png   # Anti-Hallucination Safeguard Demo
│   └── 05_fastapi_swagger_docs.png     # FastAPI Swagger OpenAPI Documentation
│
└── tests/                              # AUTOMATED UNIT & INTEGRATION TESTS
    └── test_backend.py                 # RAG, Duty Math, Guardrails & FastAPI Tests
```

---

## 🚀 Quickstart: Running the Application

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Optional: Configure Google Gemini Live Mode
Copy `.env.example` to `.env` and add your Google Gemini API key (`GEMINI_API_KEY=...`).  
*If omitted, the application automatically operates in **Deterministic Offline Hybrid RAG Mode**.*

### 3. Run Automated Verification Tests
```powershell
python -u tests/test_backend.py
```
*Verified Output:* All preset classification, compound duty math (`30.98%`), out-of-scope guardrails, vague-input guardrails, and FastAPI route checks pass.

### 4. Launch the Backend API
```powershell
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive Swagger API Documentation: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

### 5. Launch the Streamlit Frontend Web App
In a separate terminal:
```powershell
python -m streamlit run frontend/streamlit_app.py
```
The application opens in your browser at `http://localhost:8501`.

---

## 🎯 Testing Core Use Cases

1. **Artifax Mini UPS (`8504.40.90`):**
   - Select **"Artifax Mini UPS for WiFi Routers"** in the sidebar.
   - Verify **HSN `8504.40.90`**, **GRI Rule 3(b)** explanation ruling out `8507.60.00`, compound duty **`30.98%`** (`10% BCD + 1% SWS + 18% IGST`), mandatory **BIS CRS (`IS 16242 Part 1` & `IS 16046 Part 2`)**, and 9-point pre-import checklist.
2. **Anti-Hallucination Guardrail (`OUT_OF_SCOPE_OR_UNCERTAIN`):**
   - Select **"Guardrail Test: Wooden Dining Chair (Out-of-Scope)"** in the sidebar.
   - Verify the assistant blocks synthetic HSN guesses and directs staff to ICEGATE TGI / Customs Broker verification.

---

## 🛠️ AI Tools & Technologies Used
- **Backend & API:** Python 3.13, FastAPI, Uvicorn, Pydantic v2, httpx
- **Frontend UI:** Streamlit, Pandas
- **AI / RAG:** Hybrid Normalized TF-IDF Semantic Retrieval, Google Gemini REST API (`gemini-2.5-flash`) with Constrained RAG Grounding

---

