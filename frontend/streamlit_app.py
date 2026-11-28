"""
 Import AI — Interactive Streamlit Web Application.
AI-assisted import classification, duty calculation, BIS compliance, anti-hallucination guardrails,
and optional Google Gemini Live LLM reasoning.
"""

import os
import sys
import httpx
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from backend.models import ProductInputRequest, ClassificationResponse
from backend.classification_service import classification_service
from backend.rag_engine import rag_engine

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

# Page Configuration
st.set_page_config(
    page_title=" Import AI Assistant",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for an executive look
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .hsn-badge {
        background-color: #EFF6FF;
        border: 2px solid #3B82F6;
        border-radius: 8px;
        padding: 12px 18px;
        font-family: monospace;
        font-size: 1.6rem;
        font-weight: 700;
        color: #1D4ED8;
        display: inline-block;
    }
    .uncertain-badge {
        background-color: #FFFBEB;
        border: 2px solid #F59E0B;
        border-radius: 8px;
        padding: 12px 18px;
        font-family: monospace;
        font-size: 1.3rem;
        font-weight: 700;
        color: #B45309;
        display: inline-block;
    }
    .trust-pill {
        padding: 3px 9px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    .pill-verified { background-color: #DEF7EC; color: #03543F; }
    .pill-ai { background-color: #E0E7FF; color: #3730A3; }
    .pill-review { background-color: #FEF3C7; color: #92400E; }
    .alert-box {
        padding: 14px;
        border-radius: 8px;
        margin-bottom: 15px;
    }
    .alert-danger {
        background-color: #FEF2F2;
        border-left: 4px solid #EF4444;
        color: #991B1B;
    }
    .alert-warning {
        background-color: #FFFBEB;
        border-left: 4px solid #F59E0B;
        color: #92400E;
    }
    .alert-success {
        background-color: #F0FDF4;
        border-left: 4px solid #22C55E;
        color: #166534;
    }
    .alert-info {
        background-color: #EFF6FF;
        border-left: 4px solid #3B82F6;
        color: #1E40AF;
    }
</style>
""", unsafe_allow_html=True)


SAMPLE_PRESETS = {
    "Artifax Mini UPS for WiFi Routers": {
        "name": "Artifax Mini UPS for WiFi Routers & Modems",
        "desc": "Uninterruptible DC power supply with integrated 7800mAh lithium-ion battery pack, auto-cut micro-controller circuit, 12V 2A output, dual DC patch cables, fireproof ABS casing.",
        "mat": "Fire-retardant ABS enclosure, populated PCB, 3x 18650 Li-ion cells, copper DC wiring",
        "use": "Uninterrupted DC power backup for optical network terminals (ONT) and Wi-Fi routers during home/office power outages",
        "origin": "China"
    },
    "Lithium-Ion Replacement Battery Pack": {
        "name": "7.4V 2600mAh Rechargeable Lithium-ion Battery Pack",
        "desc": "Standalone rechargeable lithium-ion battery pack with internal PCM protection board, JST connector, bare battery pack for hardware replacement.",
        "mat": "2x 18650 cylindrical Li-ion cells in series, nickel strips, PVC heat shrink wrap, protection circuit module (PCM)",
        "use": "Replacement rechargeable battery power pack for portable electronics",
        "origin": "China"
    },
    "Enterprise Gigabit Wi-Fi 6 Router": {
        "name": "AX1800 Dual-Band Gigabit Wi-Fi 6 Router",
        "desc": "Wireless network routing apparatus with 4 external high-gain antennas, 1 Gigabit WAN port, 4 Gigabit LAN ports, 802.11ax 2.4GHz & 5GHz dual-band wireless transmission.",
        "mat": "Plastic chassis, RF transceiver mainboard, heatsink, antennas, external 12V 1.5A power adapter",
        "use": "Data transmission, reception, and packet routing in local area computer networks",
        "origin": "Vietnam"
    },
    "DC Splitter Connection Cables": {
        "name": "DC Power Male to Dual Male Splitter Patch Cable",
        "desc": "Molded low-voltage DC power interconnection cables with 5.5mm x 2.1mm barrel jacks, 20AWG copper wire, 30cm length.",
        "mat": "Copper stranded conductors, PVC insulation, nickel-plated barrel connectors",
        "use": "Interconnection cable for distributing 12V DC power from a Mini UPS to both modem and router simultaneously",
        "origin": "China"
    },
    "Guardrail Test: Wooden Dining Chair (Out-of-Scope)": {
        "name": "Solid Oak Wooden Dining Chair",
        "desc": "Handcrafted solid oak wood dining chair with cushioned fabric seat for residential indoor furniture.",
        "mat": "Solid oak hardwood timber, polyester upholstery cushion",
        "use": "Residential dining room seating furniture",
        "origin": "Vietnam"
    }
}


def run_classification(req: ProductInputRequest, api_key: str) -> tuple[ClassificationResponse, str]:
    """
    Prefers calling the running FastAPI backend over HTTP,
    with automatic in-process fallback if Streamlit is launched standalone.
    """
    headers = {}
    if api_key:
        headers["X-Gemini-Api-Key"] = api_key

    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                f"{API_BASE_URL}/api/v1/classify",
                json=req.model_dump(),
                headers=headers
            )
            if resp.status_code == 200:
                return ClassificationResponse(**resp.json()), "FastAPI REST Backend"
    except Exception:
        pass

    return classification_service.classify_product(req, gemini_api_key=api_key or None), "Direct In-Process Service"


def render_sidebar():
    """Renders control panel, Gemini LLM toggle, and sample selectors in sidebar."""
    st.sidebar.markdown("## 📦  Import AI")
    st.sidebar.caption("AI Intern Candidate Assignment | Task A")
    st.sidebar.markdown("---")

    st.sidebar.subheader("🚀 1-Click Evaluation Presets")
    preset_choice = st.sidebar.selectbox(
        "Load Preset Product:",
        ["[Select Preset]"] + list(SAMPLE_PRESETS.keys())
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🤖 AI Engine Configuration")
    use_gemini = st.sidebar.toggle(
        "Enable Google Gemini Live LLM",
        value=bool(os.getenv("GEMINI_API_KEY", "").strip()),
        help="Uses Google Gemini over retrieved RAG context. Automatically falls back to Offline Verified Mode if no key is provided."
    )
    gemini_key_input = ""
    if use_gemini:
        env_key_present = bool(os.getenv("GEMINI_API_KEY", "").strip())
        gemini_key_input = st.sidebar.text_input(
            "Gemini API Key (Optional if set in .env)",
            type="password",
            placeholder="AIza..." if not env_key_present else "Loaded from .env (override here)"
        )

    st.sidebar.markdown("---")
    st.sidebar.subheader("📚 Indexed Regulatory Sources")
    st.sidebar.markdown("""
    - **CBIC:** Customs Tariff Schedule (Ch. 85)
    - **DGFT:** ITC-HS Import Policy 2023–2024
    - **ICEGATE:** Trade Guide on Imports (TGI)
    - **BIS:** Compulsory Registration Order 2021
    - **CPCB:** Battery & E-Waste Rules 2022
    """)
    st.sidebar.markdown(f"**Indexed Tariff Lines:** `{len(rag_engine.records)} core records`")
    st.sidebar.markdown("---")
    st.sidebar.caption("Truview  Pvt. Ltd. © 2026")

    return preset_choice, use_gemini, gemini_key_input


def main():
    preset_choice, use_gemini, gemini_key_input = render_sidebar()

    st.markdown('<div class="main-header"> Import AI Assistant</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">'
        'AI-Assisted Customs Classification, Duty Computation & Compliance Research for Electronics Imports'
        '</div>',
        unsafe_allow_html=True
    )

    if "p_name" not in st.session_state:
        st.session_state.p_name = ""
        st.session_state.p_desc = ""
        st.session_state.p_mat = ""
        st.session_state.p_use = ""
        st.session_state.p_origin = "China"
        st.session_state.last_preset = "[Select Preset]"

    if preset_choice != "[Select Preset]" and preset_choice != st.session_state.last_preset:
        selected = SAMPLE_PRESETS[preset_choice]
        st.session_state.p_name = selected["name"]
        st.session_state.p_desc = selected["desc"]
        st.session_state.p_mat = selected["mat"]
        st.session_state.p_use = selected["use"]
        st.session_state.p_origin = selected["origin"]
        st.session_state.last_preset = preset_choice

    origins = ["China", "Vietnam", "Taiwan", "Malaysia", "South Korea", "United States", "European Union"]
    origin_idx = origins.index(st.session_state.p_origin) if st.session_state.p_origin in origins else 0

    with st.expander("📋 Product Specification & Import Parameters", expanded=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            p_name = st.text_input(
                "Product Commercial Name *",
                value=st.session_state.p_name,
                placeholder="e.g. Artifax Mini UPS for WiFi Routers"
            )
        with col2:
            p_origin = st.selectbox("Country of Origin / Shipment *", origins, index=origin_idx)

        p_desc = st.text_area(
            "Detailed Technical Description & Electrical Specs *",
            value=st.session_state.p_desc,
            placeholder="e.g. Uninterruptible DC power supply with integrated 7800mAh lithium-ion battery pack, auto-cut micro-controller circuit, 12V 2A output...",
            height=100
        )

        col3, col4 = st.columns(2)
        with col3:
            p_mat = st.text_input(
                "Material Composition",
                value=st.session_state.p_mat,
                placeholder="e.g. Fire-retardant ABS casing, populated PCB, lithium-ion 18650 cells"
            )
        with col4:
            p_use = st.text_input(
                "Intended Function & Target Equipment",
                value=st.session_state.p_use,
                placeholder="e.g. 12V DC power backup for routers and modems during grid power cuts"
            )

        submit_btn = st.button("🔍 Run Import Classification & Compliance Analysis", type="primary", use_container_width=True)

    if submit_btn or (preset_choice != "[Select Preset]" and p_name and p_desc):
        if not p_name or not p_desc:
            st.error("Please provide both Product Commercial Name and Detailed Technical Description.")
            return

        with st.spinner("Analyzing product specs against CBIC Customs Tariff, DGFT ITC-HS, and BIS CRS databases..."):
            req = ProductInputRequest(
                product_name=p_name,
                description=p_desc,
                material_composition=p_mat or None,
                intended_use=p_use or None,
                country_of_origin=p_origin,
                use_live_llm=use_gemini
            )
            try:
                res, transport_mode = run_classification(req, gemini_key_input)
            except Exception as e:
                st.error(f"Classification error: {str(e)}")
                return

        # Out-of-scope / Needs-more-info guardrail view
        if res.classification_status != "VERIFIED_MATCH":
            st.warning(f"⚠️ **{res.classification_status.replace('_', ' ')}** | Engine: `{res.engine_mode_used}`")
            st.markdown(f'<div class="uncertain-badge">{res.primary_hsn.formatted_hsn}</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="alert-box alert-warning">'
                f'<strong>Anti-Hallucination Safeguard Activated:</strong><br>{res.primary_hsn.gri_rationale}'
                f'</div>',
                unsafe_allow_html=True
            )
            if res.missing_information:
                st.subheader("Missing Details / Required Actions")
                for item in res.missing_information:
                    st.markdown(f"- {item}")
            st.subheader("Where to Verify Manually")
            col_v1, col_v2 = st.columns(2)
            with col_v1:
                st.link_button("🌐 Search ICEGATE Trade Guide (TGI)", res.verification_guide.icegate_tgi_url)
            with col_v2:
                st.link_button("📜 Search DGFT ITC-HS Portal", res.verification_guide.dgft_url)
            st.caption(f"⚖️ {res.legal_disclaimer}")
            return

        st.success(f"Analysis complete for **{res.product_name}** | Origin: **{p_origin}** | Mode: `{res.engine_mode_used}` ({transport_mode})")

        st.markdown(
            '<span class="trust-pill pill-verified">✓ Verified Customs Schedule</span>'
            '<span class="trust-pill pill-ai">⚡ AI-Assisted GRI Reasoning</span>'
            '<span class="trust-pill pill-review">👤 Final CHA Sign-off Required</span>',
            unsafe_allow_html=True
        )

        if res.missing_information:
            st.info("**Missing Optional Specs (Recommended for Full Audit):** " + " | ".join(res.missing_information))

        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🎯 HSN Classification",
            "💰 Duty Calculator",
            "🛡️ Restrictions & BIS Compliance",
            "📑 Pre-Import Checklist",
            "🔍 Audit Trail & Verification"
        ])

        with tab1:
            st.subheader("Recommended HSN Classification")
            col_hsn1, col_hsn2 = st.columns([1, 2])

            with col_hsn1:
                st.markdown(f'<div class="hsn-badge">{res.primary_hsn.formatted_hsn}</div>', unsafe_allow_html=True)
                st.progress(res.primary_hsn.confidence_score, text=f"Confidence: {int(res.primary_hsn.confidence_score * 100)}%")
                st.markdown(
                    f'<div class="alert-box alert-success">'
                    f'<strong>DGFT Import Policy:</strong> {res.compliance_and_restrictions.dgft_policy}'
                    f'</div>',
                    unsafe_allow_html=True
                )

            with col_hsn2:
                st.markdown("**Official Tariff Line Description:**")
                st.info(res.primary_hsn.heading_title)
                st.markdown("**General Rules for the Interpretation (GRI) Legal Rationale:**")
                st.markdown(f"_{res.primary_hsn.gri_rationale}_")

            if res.alternative_hsn_candidates:
                st.markdown("---")
                st.subheader("Alternative Tariff Lines Evaluated")
                st.caption("Customs authorities cross-examine alternative headings. Here is why alternatives were ruled out:")
                alt_rows = [
                    {
                        "Alternative HSN": alt.hsn_code,
                        "Description": alt.description,
                        "GRI Evaluation / Reason Ruled Out": alt.rejection_or_consideration_reason
                    }
                    for alt in res.alternative_hsn_candidates
                ]
                st.table(pd.DataFrame(alt_rows))

        with tab2:
            st.subheader("Customs Duty Structure (Schedule I - Customs Tariff Act)")

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Basic Customs Duty (BCD)", f"{res.tariff_structure.bcd_standard}%")
            m2.metric("Social Welfare Surcharge (SWS)", f"{res.tariff_structure.sws_rate}%", help="10% of BCD value")
            m3.metric("Integrated GST (IGST)", f"{res.tariff_structure.igst}%")
            m4.metric("Effective Landing Duty", f"{res.tariff_structure.effective_composite_duty}%", help="Compound rate on Assessable Value")

            st.caption(f"**Formula:** {res.tariff_structure.duty_calculation_note}")

            st.markdown("---")
            st.subheader("💵 Landed Cost Calculator")
            c_calc1, c_calc2 = st.columns(2)
            with c_calc1:
                cif_value = st.number_input("Enter Assessable CIF Value (INR ₹) for consignment:", min_value=1000, value=500000, step=50000)

            with c_calc2:
                bcd_val = cif_value * (res.tariff_structure.bcd_standard / 100.0)
                sws_val = bcd_val * 0.10
                igst_base = cif_value + bcd_val + sws_val
                igst_val = igst_base * (res.tariff_structure.igst / 100.0)
                total_customs = bcd_val + sws_val + igst_val
                total_landed = cif_value + total_customs

                st.write(f"- Basic Customs Duty (BCD): **₹{bcd_val:,.2f}**")
                st.write(f"- Social Welfare Surcharge (SWS): **₹{sws_val:,.2f}**")
                st.write(f"- Integrated GST (IGST): **₹{igst_val:,.2f}**")
                st.markdown(f"### Total Customs Duty: **₹{total_customs:,.2f}**")
                st.caption(f"Total Landed Cost: ₹{total_landed:,.2f}")

        with tab3:
            st.subheader("Import Policy, BIS Quality Orders & Mandatory Clearances")

            if res.compliance_and_restrictions.bis_required:
                st.markdown("""
                <div class="alert-box alert-danger">
                    <strong>⚠️ MANDATORY BIS CRS REGISTRATION REQUIRED PRIOR TO PORT ARRIVAL</strong><br>
                    This product category is notified under the Electronics and IT Goods (Requirement for Compulsory Registration) Order.
                    Foreign manufacturers must hold an active BIS Registration Number (R-Number). Unregistered consignments will be detained.
                </div>
                """, unsafe_allow_html=True)

                st.markdown("**Mandatory Indian Standards (BIS):**")
                for std in res.compliance_and_restrictions.applicable_standards:
                    with st.expander(f"📌 {std.standard_number} — {std.title}", expanded=True):
                        st.write(f"**Regulatory Body:** {std.regulatory_body}")
                        st.write(f"**Mandatory Action:** {std.mandatory_action}")
            else:
                st.success("✅ No compulsory BIS CRS registration flagged for this specific low-voltage tariff line.")

            col_wpc, col_epr = st.columns(2)
            with col_wpc:
                st.markdown("**Wireless Planning & Coordination (WPC) / ETA:**")
                if res.compliance_and_restrictions.wpc_eta_required:
                    st.warning(f"⚠️ WPC ETA Mandatory: {res.compliance_and_restrictions.wpc_note or 'Contains RF/Wi-Fi transmitter.'}")
                else:
                    st.success("✅ WPC Exempt: No active wireless RF transmitter identified.")

            with col_epr:
                st.markdown("**Environmental & Waste Management Clearances:**")
                if res.compliance_and_restrictions.epr_applicable:
                    st.info(f"♻️ **EPR Required:** {res.compliance_and_restrictions.epr_legislation}")
                else:
                    st.success("✅ Standard non-battery electronics clearance.")

        with tab4:
            st.subheader("Pre-Import Customs Documentation Checklist")
            st.markdown("Ensure every document is prepared and verified prior to shipping invoice generation:")

            for idx, doc in enumerate(res.pre_import_document_checklist):
                st.checkbox(f"{doc}", key=f"chk_{res.primary_hsn.hsn_code}_{idx}", value=(idx < 4))

            st.download_button(
                label="📥 Download Checklist as Text File",
                data="\n".join([f"[ ] {doc}" for doc in res.pre_import_document_checklist]),
                file_name=f"Import_Checklist_{res.primary_hsn.hsn_code}.txt",
                mime="text/plain"
            )

        with tab5:
            st.subheader("Audit Trail & Regulatory Verification Guide")
            st.write(f"**Primary Legal Source:** {res.verification_guide.primary_official_source}")

            col_v1, col_v2, col_v3 = st.columns(3)
            with col_v1:
                st.link_button("🌐 ICEGATE Trade Guide (TGI)", res.verification_guide.icegate_tgi_url)
            with col_v2:
                st.link_button("📜 DGFT ITC-HS Portal", res.verification_guide.dgft_url)
            with col_v3:
                st.link_button("🏢 BIS CRS Licensed Portal", res.verification_guide.bis_crs_url)

            st.markdown("#### How a Staff Member Can Verify This Output:")
            for step in res.verification_guide.steps:
                st.markdown(f"- {step}")

            st.markdown("---")
            st.markdown(f"""
            <div class="alert-box alert-info">
                <strong>AI Safety & Integrity Metadata:</strong><br>
                • Engine Mode: {res.engine_mode_used}<br>
                • Retrieval Method: {res.ai_confidence_assessment['retrieval_method']}<br>
                • LLM Status: {res.ai_confidence_assessment.get('llm_status', 'Offline Verified Mode')}<br>
                • Legal Principles: {', '.join(res.ai_confidence_assessment['gri_rules_applied'])}<br>
                • Schedule Verifiability: {res.ai_confidence_assessment['hallucination_safeguard']}<br>
                • Timestamp: {res.request_timestamp}
            </div>
            """, unsafe_allow_html=True)

            st.caption(f"⚖️ **Legal Notice:** {res.legal_disclaimer}")


if __name__ == "__main__":
    main()
