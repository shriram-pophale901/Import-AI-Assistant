# DATA PLAN —  IMPORT AI ASSISTANT
**Project:**  Import AI Assistant  

---

## 1. Regulatory Data Architecture Overview

Import regulations in India are distributed across multiple independent ministries and regulatory bodies. A reliable AI assistant cannot rely on unstructured, out-of-date web browsing; it requires a structured, version-controlled **Regulatory Knowledge Base** with strict source attribution.

```mermaid
flowchart LR
    subgraph External Sources
        CBIC[CBIC Customs Tariff & Notifications]
        DGFT[DGFT ITC-HS & Foreign Trade Policy]
        ICEGATE[ICEGATE Trade Guide on Imports]
        BIS[BIS Compulsory Registration Scheme]
        CPCB[CPCB Battery & E-Waste EPR]
    end
    
    subgraph Internal Sources
        HIST[Historical Bills of Entry & Invoices]
        BOM[Hardware Bills of Materials & Specs]
        CHA[Customs House Agent Clearance Records]
    end
    
    subgraph Ingestion & RAG Pipeline
        NORM[Schema Normalizer & Validator]
        CHUNK[Hierarchical Heading Chunking]
        VEC[ChromaDB / Vector Semantic Index]
    end
    
    External Sources --> NORM
    Internal Sources --> NORM
    NORM --> CHUNK --> VEC
```

---

## 2. Inventory of Data Sources

### A. External Regulatory Sources
| Authority | Resource Name | Primary Data Fields Extracted | Format / Availability | Update Frequency |
| :--- | :--- | :--- | :--- | :--- |
| **CBIC** (Central Board of Indirect Taxes & Customs) | First Schedule to the Customs Tariff Act, 1975 (Chapter 85) | 8-digit HSN, Standard BCD %, SWS %, IGST %, Chapter Legal Notes | PDF / Gazette (Published annually; ad-hoc notifications) | Budget day (annual) + Immediate notification updates |
| **DGFT** (Directorate General of Foreign Trade) | ITC (HS) Import Policy Schedule 1 | Policy Status (Free / Restricted / Prohibited), Import Conditions | PDF / Searchable Web Portal | Periodic Public Notices |
| **ICEGATE** (Indian Customs Electronic Gateway) | Trade Guide on Imports (TGI) & CCR | Compulsory Compliance Requirements (CCR), anti-dumping duties, port restrictions | Interactive Web Portal | Ongoing administrative updates |
| **BIS** (Bureau of Indian Standards) | Compulsory Registration Scheme (CRS) Order List | Mandated Indian Standards (IS), Scope of electronics covered, lab guidelines | PDF & Portal Database (`crsbis.in`) | Quarterly additions / amendments |
| **CPCB** (Central Pollution Control Board) | E-Waste & Battery Waste Management Rules | Extended Producer Responsibility (EPR) registration mandates | Environmental Gazette notifications | Annual compliance revisions |
| **WCO** (World Customs Organization) | Harmonized System Explanatory Notes | Section XVI Notes, GRI 1-6 legal precedents, composite goods rules | Official HS Nomenclature Manual | 5-year cycle (HS 2022 current) |

### B. Internal Company Data Sources 
| Source Type | Description | Value to Assistant |
| :--- | :--- | :--- |
| **Historical Bills of Entry (BOE)** | Past customs filings accepted by Indian customs at Nhava Sheva / Air Cargo Delhi | Serves as high-confidence historical ground truth for SKUs. |
| **Supplier Product Datasheets & BOMs** | Factory component breakdowns for Artifax Mini UPS and accessories | Provides exact chemical compositions, battery specs (mAh, Wh), and circuit topologies. |
| **CHA Audit Notes & Pre-clearance Logs** | Written opinions from licensed Customs House Agents | Captures port-specific assessment officer practices and recent classification rulings. |

---

## 3. Data Ingestion, Processing & Chunking Strategy

### The Risk of Naive Chunking:
Standard RAG systems chunk documents by arbitrary character counts (e.g., 500 characters). In customs tariffs, this is fatal: splitting an 8-digit tariff line away from its Chapter or Section Legal Note destroys legal interpretability.

### Hierarchical Heading-Aware Chunking:
Our ingestion engine splits regulatory documents along statutory boundaries:
1. **Chapter Level:** Preserves overarching Chapter 85 legal exclusions and definitions.
2. **4-Digit Heading Level:** Captures the broad family (e.g., `8504`: Static converters).
3. **8-Digit National Tariff Line Level:** Bundles the exact code (`8504.40.90`), description, tariff rates (BCD/IGST), DGFT policy condition, and BIS standard into an atomic, self-contained JSON vector record.

```json
{
  "hsn_code": "85044090",
  "formatted_hsn": "8504.40.90",
  "heading": "8504",
  "description": "Electrical static converters - Other (Uninterruptible Power Supply (UPS) <= 1.5 kVA)",
  "effective_date": "2024-02-01",
  "source_document": "CBIC_Customs_Tariff_2024_Ch85.pdf",
  "authority": "CBIC / DGFT",
  "policy": "Free",
  "bis_standard": "IS 16242 (Part 1):2014",
  "is_superseded": false
}
```

---

## 4. Keeping Data Current & Handling Outdated Regulations

### A. Lifecycle Update Triggers
1. **Annual Union Budget Trigger (February 1st):**
   - The Indian Union Budget routinely alters customs tariffs, basic customs duties, and exemptions.
   - *Protocol:* System automatically triggers an ETL reload of the Finance Act First Schedule for Chapter 84 and 85 within 24 hours of budget tabling.
2. **CBIC Tariff Exemption Notifications:**
   - Ad-hoc notifications (e.g., phased manufacturing program duty hikes).
   - *Protocol:* Incremental daily delta ingestion from official CBIC RSS/Gazette feeds.
3. **DGFT Policy Circulars & Public Notices:**
   - Notifications altering import conditions (e.g., laptop/server import restrictions).
   - *Protocol:* Weekly validation of policy status tags against DGFT import policy amendments.

### B. Sunset & Deprecation Protocol for Outdated Information
- Every indexed record carries `effective_from` and `effective_to` metadata fields.
- When an amendment notification is published, the old record is flagged as `"is_superseded": true` with a pointer to the superseding notification number.
- In queries, only active records (`is_superseded: false`) are supplied to the RAG context.
- Any calculation referencing a schedule older than 90 days displays an amber watermark:  
  `[Verification Advisory: Verify with latest CBIC notification]`.

---

## 5. Indian Customs API Realities vs. Document Synchronization
A common misconception in candidate proposals is assuming direct REST API connectivity to ICEGATE or DGFT. In reality:
- ICEGATE and DGFT do not provide open, unauthenticated public REST APIs for real-time tariff queries.
- Official portals use session CAPTCHAs and strict access controls.
- **Our Robust Engineering Approach:** Rather than relying on fragile, anti-bot-blocked web scrapers, the system operates on **verified, versioned local regulatory vector snapshots synchronized via structured ETL pipelines**, guaranteeing 100% uptime, zero latency, and verified consistency.
