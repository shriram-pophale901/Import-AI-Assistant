# BUILD PLAN —  IMPORT AI ASSISTANT
**Project:**  Import AI Assistant  


---

## 1. Technology Stack Selection & Deep Justification

The assignment prompt specifically invited evaluation across platforms like **Bubble, Replit, Make, Google Sheets, and custom LLM APIs**. Below is our architectural evaluation matrix:

| Technology Option | Suitability for Import AI | Evaluation & Trade-offs | Verdict |
| :--- | :--- | :--- | :--- |
| **No-Code / Low-Code (Bubble, Make)** | Low | Excellent for generic CRM workflows, but severely limited for complex RAG pipelines, mathematical customs duty compounding, hierarchical vector searches, and custom Pydantic schema validation. High vendor lock-in. | **Rejected** for core AI engine |
| **Google Sheets + Apps Script** | Low | Great for ad-hoc formula lookups, but lacks semantic embedding search, breaks under dense legal text, cannot enforce GRI classification rules, and offers zero enterprise audit trails. | **Rejected** for primary application |
| **Cloud IDE (Replit)** | Medium | Good for quick throwaway scripts, but constrained by ephemeral environments, dependency limits, and high latency for local vector databases. | **Rejected** for production baseline |
| **Python + FastAPI + Streamlit + Hybrid RAG + Google Gemini API** | **High (Optimal)** | **Industry-standard AI engineering stack.** Modular, open-source, testable, type-safe (Pydantic), low-latency, and runs both locally (offline fallback) and with live Google Gemini reasoning. | **SELECTED STACK** |

---

## 2. Selected System Architecture

```mermaid
graph TD
    subgraph Frontend Client
        UI[Streamlit Web UI / Responsive Dashboard]
    end

    subgraph API Gateway & Controller Layer
        API[FastAPI Application Server]
        VAL[Pydantic Request & Response Validators]
        AUTH[API Key & Session Manager]
    end

    subgraph Intelligence & RAG Core
        SERVICE[Customs Classification Service]
        GRI[GRI Legal Rules Evaluator (Rule 1 & 3b)]
        DUTY[Compound Duty Calculator (BCD, SWS, IGST)]
        CHECKLIST[Documentation & BIS Matrix Synthesizer]
    end

    subgraph Storage & Retrieval Layer
        RAG[Hybrid Vector & Keyword RAG Engine]
        VEC[(In-Memory Normalized TF-IDF Vector Store)]
        DATA[(Curated Customs Tariff & BIS Database)]
    end

    subgraph External LLM Layer (Optional Live Mode)
        LLM[Google Gemini REST API (gemini-2.5-flash)]
    end

    UI <-->|HTTP / REST API| API
    API --> VAL
    VAL --> SERVICE
    SERVICE --> GRI
    SERVICE --> DUTY
    SERVICE --> CHECKLIST
    SERVICE <--> RAG
    RAG <--> VEC
    RAG <--> DATA
    SERVICE -.->|Structured JSON Prompts| LLM
```

---

## 3. Component Breakdown

### 1. Presentation Layer (Streamlit Frontend)
- **Why Streamlit?** Allows rapid authoring of executive-ready, interactive web dashboards in pure Python without frontend bloat (React/Vue/Webpack).
- **Features:** Multi-field product input forms, 1-click test presets, real-time landed cost calculators, visual compliance warning alerts, and downloadable pre-import checklists.

### 2. Service Orchestration Layer (FastAPI Backend)
- **Why FastAPI?** Asynchronous, lightning-fast execution, auto-generating Swagger/OpenAPI documentation (`/docs`), and rigorous runtime schema validation via Pydantic.
- **Endpoints:**
  - `POST /api/v1/classify`: Ingests product specs, runs RAG, executes GRI logic, returns structured classification response.
  - `GET /api/v1/hsn/{code}`: Direct lookup for individual 8-digit tariff lines.
  - `GET /api/v1/sources`: Reports indexed regulatory schedules, timestamps, and active gazette dates.
  - `GET /api/v1/presets`: Pre-loaded test cases for 1-click demo execution.

### 3. Knowledge Retrieval Layer (Hybrid RAG Engine)
- **Vector Store:** In-Memory Normalized TF-IDF Vector Space with cosine similarity matching and exact HSN numerical indexing.
- **Hybrid Search:** Combines semantic vector retrieval (understanding "mini ups for router") with sparse keyword boosting and exact code filtering (finding specific codes like `8504.40.90`).
- **Anti-Hallucination Threshold:** Queries below `0.18` relevance score or under 3 meaningful tokens trigger `OUT_OF_SCOPE_OR_UNCERTAIN` / `NEEDS_MORE_INFO` rather than forcing a synthetic HSN match.
- **Zero-Dependency Guarantee & Gemini Live Mode:** Runs via Google Gemini (`backend/llm_client.py`) when `GEMINI_API_KEY` is provided, and seamlessly falls back to Deterministic Offline Hybrid RAG when no API key is configured.

### 4. Classification & Legal Rules Engine
- Enforces the **General Rules for the Interpretation of Customs Tariff (GRI)**:
  - **GRI Rule 1:** Evaluates terms of headings and Section/Chapter notes.
  - **GRI Rule 3(b):** Determines essential character for composite products (e.g., verifying that a Mini UPS with built-in lithium cells is classified as a static converter under `8504.40.90` rather than an accumulator under `8507.60.00`).

---

## 4. Security, Access Control & Privacy
1. **Confidentiality of  Commercial Data:**
   - Bills of Materials (BOMs), unit supplier invoice costs, and margins are processed in memory and never logged to external third-party model training pipelines.
2. **Deterministic Output Safeguards:**
   - The LLM is constrained to output solely from verified tariff records. It is mathematically prevented from inventing non-existent HSN codes.
3. **Statutory Disclaimers & Audit Logging:**
   - Every classification output is tagged with an ISO-8601 UTC timestamp, source document version, and legal notice stating that final assessment rests with the proper officer of customs under Section 17 of the Customs Act, 1962.

---

## 5. Scaling Roadmap (From Prototype to Enterprise Microservice)

```
[Phase 1: Current Prototype]
  • Streamlit Web UI + FastAPI Service
  • In-Memory Hybrid Vector Store
  • Chapter 85 Seed Regulatory Database

[Phase 2: Departmental Deployment]
  • PostgreSQL with pgvector for multi-user persistent storage
  • Automated daily CBIC & DGFT Gazette scraper pipeline
  • PDF/Excel BOM parsing for bulk import consignment screening

[Phase 3: Enterprise ERP Integration]
  • SAP / Oracle ERP webhook integration for auto-classifying Purchase Requisitions
  • Active ICEGATE Digital Signature (DSC) integration for automated Bill of Entry filing
```
