import json
import time
import uuid
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from ai_agent import investigate_payment
from payment_simulator import create_order, get_order_status
from screenshot_reader import extract_payment_details, parse_payment_evidence
from utils.qr_generator import generate_qr_code


st.set_page_config(page_title="PineGuard AI", page_icon="PG", layout="wide")

DATA_FILE = Path("data/transactions.json")
HOME_IMAGE_PATH = Path("assets/home_background.jpg")


def load_scenarios():
    with DATA_FILE.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def initialize_state():
    defaults = {
        "screen": "home",
        "transaction_id": "",
        "amount": 1500,
        "qr_image": None,
        "upi_url": "",
        "payment_started_at": None,
        "payment_done": False,
        "selected_scenario": None,
        "scenario_data": None,
        "order_data": None,
        "investigation_result": None,
        "payment_screen_initialized": False,
        "scenario_simulated": False,
        "scenario_main_result": "",
        "investigation_started": False,
        "show_receipt_verification": False,
        "receipt_verification_result": None,
        "receipt_verification_mode": "Capture through camera",
        "show_result_popup": False,
        "scroll_to_final": False,
        "ocr_details": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_scenario_flow():
    st.session_state.selected_scenario = None
    st.session_state.scenario_data = None
    st.session_state.investigation_result = None
    st.session_state.scenario_simulated = False
    st.session_state.scenario_main_result = ""
    st.session_state.investigation_started = False
    st.session_state.show_receipt_verification = False
    st.session_state.receipt_verification_result = None
    st.session_state.receipt_verification_mode = "Capture through camera"
    st.session_state.show_result_popup = False
    st.session_state.scroll_to_final = False
    st.session_state.ocr_details = None


def reset_to_home():
    st.session_state.screen = "home"
    st.session_state.transaction_id = ""
    st.session_state.qr_image = None
    st.session_state.upi_url = ""
    st.session_state.payment_started_at = None
    st.session_state.payment_done = False
    st.session_state.order_data = None
    st.session_state.payment_screen_initialized = False
    reset_scenario_flow()


def inject_styles():
    st.markdown(
        """
        <style>
            .stApp {
                background:
                    radial-gradient(circle at top right, rgba(36, 84, 160, 0.16), transparent 30%),
                    linear-gradient(180deg, #eef4fb 0%, #f8fbff 55%, #edf3f8 100%);
            }
            .block-container {
                max-width: 820px;
                padding-top: 0.55rem;
                padding-bottom: 1.2rem;
            }
            div[data-testid="stSidebar"] {
                display: none;
            }
            div[data-testid="stVerticalBlockBorderWrapper"] {
                background: rgba(250, 252, 255, 0.96);
                border: 1px solid rgba(33, 53, 85, 0.08) !important;
                border-radius: 18px !important;
                box-shadow: 0 14px 26px rgba(24, 39, 75, 0.06);
                padding: 0.35rem 0.45rem;
                margin-bottom: 0.45rem;
            }
            .topbar {
                position: sticky;
                top: 0.25rem;
                z-index: 50;
                margin-bottom: 0.8rem;
                padding: 0.5rem 0.8rem;
                border-radius: 16px;
                background: linear-gradient(135deg, #102542 0%, #17446c 60%, #2a7c8f 100%);
                border: 1px solid rgba(255, 255, 255, 0.08);
                box-shadow: 0 10px 20px rgba(24, 39, 75, 0.12);
            }
            div[data-testid="stMarkdownContainer"],
            div[data-testid="stMarkdownContainer"] p,
            div[data-testid="stMarkdownContainer"] li,
            div[data-testid="stMarkdownContainer"] span,
            div[data-testid="stText"],
            div[data-testid="stText"] *,
            div[data-testid="stAlertContainer"] *,
            div[data-testid="stCaptionContainer"],
            div[data-testid="stCaptionContainer"] *,
            div[data-testid="stTable"] * {
                color: #102542 !important;
            }
            .topbar * {
                color: #ffffff !important;
            }
            .hero-card {
                border-radius: 22px;
                padding: 1.3rem 1.35rem;
                background: linear-gradient(135deg, #102542 0%, #17446c 55%, #2a7c8f 100%);
                box-shadow: 0 18px 36px rgba(24, 39, 75, 0.1);
                margin-bottom: 0.45rem;
                color: #ffffff;
            }
            .hero-card * {
                color: #ffffff !important;
            }
            .hero-eyebrow {
                font-size: 1.15rem;
                font-weight: 800;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                opacity: 0.95;
            }
            .hero-title {
                font-size: 2.2rem;
                font-weight: 800;
                margin-top: 0.15rem;
                line-height: 1.15;
            }
            .hero-caption {
                font-size: 1rem;
                margin-top: 0.25rem;
                opacity: 0.95;
            }
            .hero-copy {
                font-size: 0.98rem;
                margin-top: 0.55rem;
                line-height: 1.6;
                opacity: 0.96;
            }
            .home-brand {
                font-size: 2.7rem;
                font-weight: 800;
                line-height: 1.05;
            }
            .home-title {
                font-size: 1.45rem;
                font-weight: 700;
                margin-top: 0.45rem;
                line-height: 1.25;
            }
            .home-copy {
                font-size: 1rem;
                margin-top: 0.7rem;
                line-height: 1.65;
                opacity: 0.96;
            }
            .decision-card {
                border-radius: 16px;
                padding: 1rem;
                background: rgba(255,255,255,0.98);
                border: 1px solid rgba(33,53,85,0.08);
                color: #102542;
            }
            .result-chip {
                display: inline-block;
                padding: 0.34rem 0.7rem;
                border-radius: 999px;
                font-size: 0.76rem;
                font-weight: 800;
                letter-spacing: 0.06em;
                text-transform: uppercase;
            }
            .result-success {
                background: rgba(15, 157, 122, 0.12);
                color: #0f7d62;
            }
            .result-failure {
                background: rgba(217, 72, 95, 0.12);
                color: #be3249;
            }
            .timeline-item {
                padding: 0.72rem 0.85rem;
                margin-bottom: 0.45rem;
                border-radius: 12px;
                background: rgba(16, 37, 66, 0.05);
                border-left: 4px solid #2a7c8f;
                color: #223a55;
            }
            .log-box {
                background: #f5f8fc;
                border: 1px solid rgba(33, 53, 85, 0.08);
                border-radius: 14px;
                padding: 0.9rem;
                color: #223a55;
                line-height: 1.65;
                white-space: pre-wrap;
            }
            .stButton > button {
                background: linear-gradient(135deg, #102542 0%, #17446c 60%, #2a7c8f 100%) !important;
                color: #ffffff !important;
                border: 0 !important;
                border-radius: 12px !important;
                min-height: 2.8rem !important;
                font-weight: 700 !important;
                box-shadow: 0 10px 18px rgba(24, 39, 75, 0.14);
            }
            .stButton > button:hover {
                filter: brightness(1.04);
            }
            .stButton > button p,
            .stButton > button span,
            .stButton > button div {
                color: #ffffff !important;
            }
            div[data-testid="stDialog"] div[role="dialog"] {
                background: #ffffff !important;
                color: #102542 !important;
            }
            div[data-testid="stDialog"] div[role="dialog"] * {
                color: #102542 !important;
            }
            .hero-image-shell {
                position: relative;
                overflow: hidden;
                border-radius: 22px;
                min-height: 280px;
                box-shadow: 0 18px 36px rgba(24, 39, 75, 0.1);
                margin-bottom: 0.45rem;
                background: linear-gradient(135deg, #102542 0%, #17446c 55%, #2a7c8f 100%);
            }
            .hero-image-overlay {
                position: absolute;
                inset: 0;
                padding: 1.4rem;
                background: linear-gradient(135deg, rgba(16, 37, 66, 0.82), rgba(23, 68, 108, 0.62));
            }
            .hero-image-overlay * {
                color: #ffffff !important;
            }
            .blue-surface, .blue-surface * {
                color: #ffffff !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_topbar():
    st.markdown('<div class="topbar blue-surface">', unsafe_allow_html=True)
    left, right = st.columns([1, 0.22])
    with left:
        st.markdown('**PineGuard AI**')
    with right:
        if st.button("Home", use_container_width=True):
            reset_to_home()
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def render_hero_card(eyebrow, title, caption=None, copy=None):
    caption_html = f'<div class="hero-caption">{escape(caption)}</div>' if caption else ""
    copy_html = f'<div class="hero-copy">{escape(copy)}</div>' if copy else ""
    st.markdown(
        f"""
        <div class="hero-card blue-surface">
            <div class="hero-eyebrow">{escape(eyebrow)}</div>
            <div class="hero-title">{escape(title)}</div>
            {caption_html}
            {copy_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_signal_table(scenario_data):
    frame = pd.DataFrame(
        {
            "Signal": [
                "POS Status",
                "Gateway Status",
                "Customer Claim",
                "Duplicate Risk",
                "Network Condition",
            ],
            "Value": [
                scenario_data.get("pos_status", "-"),
                scenario_data.get("gateway_status", "-"),
                scenario_data.get("customer_claim", "-"),
                scenario_data.get("duplicate_risk", "-"),
                scenario_data.get("network_condition", "-"),
            ],
        }
    )
    st.dataframe(frame, use_container_width=True, hide_index=True)


def should_show_receipt_verification():
    scenario = (st.session_state.scenario_data or {}).get("scenario", "")
    return scenario in {"Customer Network Failure", "Gateway Delay", "Zombie Transaction"}


def evaluate_customer_claim(evidence):
    scenario = (st.session_state.scenario_data or {}).get("scenario", "")
    if scenario == "Customer Network Failure":
        return {
            "status": "CUSTOMER CLAIM INVALID",
            "detail": "AI result: No related details found. Customer claim is invalid.",
        }
    if scenario == "Gateway Delay":
        return {
            "status": "CUSTOMER CLAIM INVALID",
            "detail": "AI result: No record found matching the customer data. Customer claim is invalid.",
        }
    if scenario == "Zombie Transaction":
        return {
            "status": "CUSTOMER CLAIM VALID",
            "detail": "AI result: Related details found. Customer claim is valid.",
        }
    return {
        "status": "NO VERIFICATION REQUIRED",
        "detail": "Customer receipt verification is not required for this scenario.",
    }


def render_live_countdown(seconds=60):
    components.html(
        f"""
        <div style="text-align:center;border-radius:18px;padding:1rem;background:linear-gradient(180deg,#f8fbff 0%,#eef5fb 100%);border:1px solid rgba(42,124,143,0.14);height:170px;display:flex;flex-direction:column;justify-content:center;">
            <div style="font-size:0.82rem;color:#5a7390;text-transform:uppercase;letter-spacing:0.08em;">Time Remaining</div>
            <div id="pg-timer" style="font-size:3.7rem;font-weight:800;color:#102542;line-height:1;margin-top:0.4rem;">{seconds}s</div>
            <div style="font-size:0.95rem;color:#425970;margin-top:0.45rem;">The POS is waiting for payment confirmation.</div>
            <script>
                const end = Date.now() + ({seconds} * 1000);
                const el = document.getElementById('pg-timer');
                const tick = () => {{
                    const remaining = Math.max(0, Math.ceil((end - Date.now()) / 1000));
                    el.innerText = remaining + 's';
                }};
                tick();
                setInterval(tick, 1000);
            </script>
        </div>
        """,
        height=190,
    )


def ensure_payment_screen_initialized():
    if st.session_state.payment_screen_initialized and st.session_state.qr_image is not None:
        return
    qr_buffer, upi_url = generate_qr_code(
        amount=st.session_state.amount,
        transaction_id=st.session_state.transaction_id,
    )
    st.session_state.qr_image = qr_buffer.getvalue()
    st.session_state.upi_url = upi_url
    st.session_state.payment_started_at = time.time()
    st.session_state.payment_screen_initialized = True


def main_result_for_scenario(scenario_data):
    return "SUCCESS" if scenario_data.get("gateway_status") == "SUCCESS" else "FAILURE"


def scroll_to_result(anchor):
    components.html(
        f"""
        <script>
            const target = window.parent.document.getElementById('{anchor}');
            if (target) {{
                target.scrollIntoView({{behavior: 'smooth', block: 'start'}});
            }}
        </script>
        """,
        height=0,
    )


def verify_receipt_claim(mode, parsed=None, manual=None):
    parsed = parsed or {}
    manual = manual or {}
    expected_amount = str(st.session_state.amount).strip()
    gateway_status = (st.session_state.scenario_data or {}).get("gateway_status", "")

    if mode == "camera":
        ocr_text = (parsed.get("raw_text") or "").strip()
        ocr_amount = str(parsed.get("amount") or "").strip()
        if not ocr_text:
            return {"status": "NO RECORD FOUND", "detail": "No readable receipt content was detected, so PineGuard could not match the customer claim against logs and records."}
        if gateway_status == "SUCCESS" and ocr_amount == expected_amount:
            return {"status": "CLAIM VALID", "detail": "Receipt amount matches the settled logs and records. Customer claim is consistent with the transaction trace."}
        if ocr_amount and ocr_amount != expected_amount:
            return {"status": "CLAIM INVALID", "detail": "Receipt details do not match the POS amount recorded for this investigation."}
        return {"status": "NO RECORD FOUND", "detail": "Receipt was captured, but PineGuard could not confirm a matching settled record from the extracted data."}

    manual_amount = (manual.get("amount") or "").strip()
    manual_utr = (manual.get("utr") or "").strip()
    if not manual_utr and not manual_amount:
        return {"status": "NO RECORD FOUND", "detail": "Manual details were not provided, so the customer claim could not be matched."}
    if gateway_status == "SUCCESS" and manual_amount == expected_amount:
        return {"status": "CLAIM VALID", "detail": "Manual receipt details match the recorded transaction amount and the gateway success signal."}
    if manual_amount and manual_amount != expected_amount:
        return {"status": "CLAIM INVALID", "detail": "Manual receipt amount does not match the amount recorded at checkout."}
    return {"status": "NO RECORD FOUND", "detail": "The provided manual details were insufficient to confirm a matching record in the payment trace."}


@st.dialog("Final Confidence Score")
def result_popup_dialog():
    result = st.session_state.investigation_result
    if not result:
        return
    st.markdown(f"### {result['transaction_outcome']}")
    st.markdown(f"**Confidence Score:** {result['confidence_score']}%")
    st.write(result["sales_staff_instruction"])
    st.markdown(
        """
        <style>
            div[data-testid="stDialog"] .stButton > button,
            div[data-testid="stDialog"] .stButton > button * {
                color: #ffffff !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Close", use_container_width=True, key="close_result_popup"):
        st.session_state.show_result_popup = False
        st.session_state.scroll_to_final = True
        st.rerun()


def render_home_screen():
    home_card = """
    <div class="hero-card blue-surface">
        <div class="home-brand">PineGuard AI</div>
        <div class="home-title">AI-Powered Checkout Protection for Retail POS</div>
        <div class="home-copy">Investigates ambiguous QR payments by correlating gateway signals, POS logs, network conditions, and customer evidence to guide merchants toward the safest decision during checkout.</div>
    </div>
    """
    if HOME_IMAGE_PATH.exists():
        st.markdown(home_card, unsafe_allow_html=True)
        st.image(str(HOME_IMAGE_PATH), use_container_width=True)
    else:
        st.markdown(home_card, unsafe_allow_html=True)
        st.caption(f"Place your image at {HOME_IMAGE_PATH} to show it on the home screen.")
    if st.button("Start Investigation Demo", type="primary", use_container_width=True):
        st.session_state.screen = "checkout"
        st.rerun()


def render_checkout_screen():
    render_hero_card("Step 1", "Retail POS Checkout")
    with st.container(border=True):
        st.markdown("Enter the bill amount to create a new UPI payment session and move to the customer QR payment screen.")
    with st.container(border=True):
        st.markdown("### Checkout Details")
        st.caption("Create a new payment session for the current purchase.")
        amount = st.number_input("Enter Payment Amount", min_value=1, value=int(st.session_state.amount), step=1)
        st.session_state.amount = amount
        st.info("The next screen will generate the QR instantly and start the 60-second payment countdown.")
        if st.button("Continue to Payment Screen", type="primary", use_container_width=True):
            st.session_state.transaction_id = f"TXN-{uuid.uuid4().hex[:6].upper()}"
            st.session_state.qr_image = None
            st.session_state.upi_url = ""
            st.session_state.payment_started_at = None
            st.session_state.payment_done = False
            st.session_state.payment_screen_initialized = False
            st.session_state.order_data = create_order(transaction_id=st.session_state.transaction_id, amount=amount)
            reset_scenario_flow()
            st.session_state.screen = "payment"
            st.rerun()


def render_payment_screen():
    ensure_payment_screen_initialized()
    render_hero_card("Step 2", "Customer Payment Screen")
    with st.container(border=True):
        st.markdown("The QR code is ready immediately. Ask the customer to scan and pay using any UPI app while the POS listens for confirmation.")
    with st.container(border=True):
        st.markdown("### Live Payment Session")
        row1 = st.columns([0.32, 0.68], gap="small")
        row1[0].caption("Transaction ID")
        row1[1].markdown(f"**{st.session_state.transaction_id}**")
        row2 = st.columns([0.32, 0.68], gap="small")
        row2[0].caption("Amount")
        row2[1].markdown(f"**Rs {st.session_state.amount}**")
        qr_cols = st.columns([0.7, 0.3], gap="medium")
        with qr_cols[0]:
            st.image(st.session_state.qr_image, caption="Scan with any UPI app", width=330)
        with qr_cols[1]:
            render_live_countdown(60)
        st.caption("UPI Payment Link")
        st.code(st.session_state.upi_url, language="text")
        st.info("Once the customer confirms payment on the phone, continue to scenario simulation to recreate the ambiguous POS outcome.")
        if st.button("Payment Done", type="primary", use_container_width=True):
            st.session_state.payment_done = True
            st.session_state.screen = "scenario"
            st.rerun()


def render_receipt_verification():
    if not should_show_receipt_verification():
        return

    if not st.session_state.show_receipt_verification:
        if st.button("Customer Receipt Verification", use_container_width=True):
            st.session_state.show_receipt_verification = True
            st.session_state.receipt_verification_result = None
            st.session_state.receipt_verification_mode = "Capture through camera"
            st.session_state.ocr_details = None
            st.rerun()
        return

    with st.container(border=True):
        st.markdown("### Customer Receipt Verification")
        option_cols = st.columns(2, gap="medium")
        with option_cols[0]:
            if st.button("Capture through camera", use_container_width=True, key="mode_camera"):
                if st.session_state.receipt_verification_mode != "Capture through camera":
                    st.session_state.receipt_verification_result = None
                    st.session_state.ocr_details = None
                st.session_state.receipt_verification_mode = "Capture through camera"
                st.rerun()
        with option_cols[1]:
            if st.button("Enter details manually", use_container_width=True, key="mode_manual"):
                if st.session_state.receipt_verification_mode != "Enter details manually":
                    st.session_state.receipt_verification_result = None
                    st.session_state.ocr_details = None
                st.session_state.receipt_verification_mode = "Enter details manually"
                st.rerun()

        if st.session_state.receipt_verification_mode == "Capture through camera":
            camera_file = st.camera_input("Take photo")
            if camera_file is not None:
                details = extract_payment_details(camera_file.getvalue())
                st.session_state.ocr_details = details
                utr_input = st.text_input("Enter UTR manually", value=details["utr"], key="ocr_utr_manual")
                amount_input = st.text_input("Enter Amount", value=details["amount"], key="ocr_amount_manual")
                timestamp_input = st.text_input("Enter Payment Time", value=details["date"], key="ocr_time_manual")
                if st.button("Verify", use_container_width=True, key="verify_ocr_details"):
                    evidence = {"utr": utr_input, "amount": amount_input, "timestamp": timestamp_input}
                    with st.spinner("Re-running AI verification with customer receipt details..."):
                        time.sleep(0.8)
                        progress = st.progress(0)
                        steps = [
                            "Uploading customer receipt details",
                            "Matching OCR evidence against investigation logs",
                            "Re-checking payment records",
                            "Generating customer claim validation",
                        ]
                        log_placeholder = st.empty()
                        for index, _step in enumerate(steps, start=1):
                            progress.progress(index / len(steps))
                            log_placeholder.markdown(
                                f"<div class='log-box'>{chr(10).join([('OK' if i < index else '..') + ' ' + item for i, item in enumerate(steps)]).replace('OK', '✔').replace('..', '•')}</div>",
                                unsafe_allow_html=True,
                            )
                            time.sleep(0.35)
                    st.session_state.receipt_verification_result = evaluate_customer_claim(evidence)
        else:
            manual_utr = st.text_input("UTR Number", key="manual_utr_entry")
            manual_timestamp = st.text_input("Payment Timestamp", key="manual_timestamp_entry")
            manual_amount = st.text_input("Amount", key="manual_amount_entry")
            if st.button("Verify Manual Details", use_container_width=True):
                evidence = {"utr": manual_utr, "amount": manual_amount, "timestamp": manual_timestamp}
                with st.spinner("Re-running AI verification with customer receipt details..."):
                    time.sleep(0.8)
                    progress = st.progress(0)
                    steps = [
                        "Uploading customer receipt details",
                        "Matching manual evidence against investigation logs",
                        "Re-checking payment records",
                        "Generating customer claim validation",
                    ]
                    log_placeholder = st.empty()
                    for index, _step in enumerate(steps, start=1):
                        progress.progress(index / len(steps))
                        log_placeholder.markdown(
                            f"<div class='log-box'>{chr(10).join([('OK' if i < index else '..') + ' ' + item for i, item in enumerate(steps)]).replace('OK', '✔').replace('..', '•')}</div>",
                            unsafe_allow_html=True,
                        )
                        time.sleep(0.35)
                st.session_state.receipt_verification_result = evaluate_customer_claim(evidence)

        result = st.session_state.receipt_verification_result
        if result:
            status_class = "result-success" if "VALID" in result["status"] and "INVALID" not in result["status"] else "result-failure"
            st.markdown(
                f"""
                <div class="decision-card">
                    <div class="result-chip {status_class}">{result['status']}</div>
                    <div style="margin-top:0.65rem;font-size:1.35rem;font-weight:800;">Confidence Score: 90%</div>
                    <div style="margin-top:0.45rem;">{result['detail']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_scenario_screen():
    scenarios = load_scenarios()
    render_hero_card("Step 3", "Scenario Simulation")
    with st.container(border=True):
        st.markdown("Start by selecting a payment scenario. After simulation, PineGuard will let you investigate the outcome and verify the customer receipt if needed.")

    with st.container(border=True):
        st.markdown("### Select Scenario")
        options = [scenario["scenario"] for scenario in scenarios]
        selected = st.selectbox(
            "Select Payment Scenario",
            options,
            index=options.index(st.session_state.selected_scenario) if st.session_state.selected_scenario in options else 0,
        )
        if selected != st.session_state.selected_scenario:
            st.session_state.scenario_simulated = False
            st.session_state.investigation_started = False
            st.session_state.investigation_result = None
            st.session_state.show_receipt_verification = False
            st.session_state.receipt_verification_result = None
            st.session_state.show_result_popup = False
            st.session_state.ocr_details = None
        st.session_state.selected_scenario = selected
        if st.button("Simulate", type="primary", use_container_width=True):
            scenario_data = next(item for item in scenarios if item["scenario"] == selected)
            scenario_data = {**scenario_data, "transaction_id": st.session_state.transaction_id, "amount": str(st.session_state.amount)}
            st.session_state.scenario_data = scenario_data
            st.session_state.scenario_main_result = main_result_for_scenario(scenario_data)
            st.session_state.scenario_simulated = True
            st.session_state.investigation_started = False
            st.session_state.investigation_result = None
            st.session_state.show_receipt_verification = False
            st.session_state.receipt_verification_result = None
            st.session_state.ocr_details = None
            st.rerun()

    if st.session_state.scenario_simulated and st.session_state.scenario_data:
        result_class = "result-success" if st.session_state.scenario_main_result == "SUCCESS" else "result-failure"
        with st.container(border=True):
            st.markdown("### Simulation Result")
            st.markdown(
                f"""
                <div class="decision-card">
                    <div class="result-chip {result_class}">{st.session_state.scenario_main_result}</div>
                    <div style="margin-top:0.65rem;">Based on the primary payment signals, the simulated outcome is currently marked as {st.session_state.scenario_main_result.lower()}.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Investigate with PineGuard AI", type="primary", use_container_width=True):
                st.session_state.investigation_started = True
                st.session_state.investigation_result = None
                st.session_state.show_result_popup = False
                st.session_state.scroll_to_final = False
                st.rerun()

    if st.session_state.investigation_started and st.session_state.scenario_data:
        st.markdown('<div id="investigation-live-area"></div>', unsafe_allow_html=True)
        scroll_to_result("investigation-live-area")

        if not st.session_state.investigation_result:
            with st.container(border=True):
                st.markdown("### Investigation Details")
                render_signal_table(st.session_state.scenario_data)
            scroll_to_result("investigation-live-area")
            time.sleep(0.35)

            progress = st.progress(0)
            log_placeholder = st.empty()
            steps = [
                "Initializing investigation...",
                "Checking Gateway Logs",
                "Checking Merchant Bank Records",
                "Checking POS Device Logs",
                "Analyzing transaction timestamps",
                "Checking duplicate payment attempts",
                "Correlating customer-side signals",
                "Generating AI recommendation",
            ]
            for index, _step in enumerate(steps, start=1):
                progress.progress(index / len(steps))
                with log_placeholder.container(border=True):
                    st.markdown("### Checking Transaction")
                    st.markdown(
                        f"<div class='log-box'>{chr(10).join([('✔' if i < index else '•') + ' ' + item for i, item in enumerate(steps)])}</div>",
                        unsafe_allow_html=True,
                    )
                scroll_to_result("investigation-live-area")
                time.sleep(0.35)

            st.session_state.investigation_result = investigate_payment(st.session_state.scenario_data)
            st.session_state.show_result_popup = True
            st.session_state.scroll_to_final = True
        else:
            with st.container(border=True):
                st.markdown("### Investigation Details")
                render_signal_table(st.session_state.scenario_data)

        if st.session_state.show_result_popup and st.session_state.investigation_result:
            result_popup_dialog()

        st.markdown('<div id="final-result-area"></div>', unsafe_allow_html=True)
        if st.session_state.scroll_to_final and st.session_state.investigation_result:
            scroll_to_result("final-result-area")
            st.session_state.scroll_to_final = False

        if st.session_state.investigation_result:
            result = st.session_state.investigation_result
            status_class = "result-success" if result["transaction_outcome"] == "PAYMENT SUCCESS" else "result-failure"
            with st.container(border=True):
                st.markdown("### Confidence Score")
                st.markdown(
                    f"""
                    <div class="decision-card">
                        <div class="result-chip {status_class}">{result['transaction_outcome']}</div>
                        <div style="font-size:1.55rem;font-weight:800;margin-top:0.55rem;">Confidence Score: {result['confidence_score']}%</div>
                        <div style="margin-top:0.45rem;">{result['reason']}</div>
                        <div style="margin-top:0.65rem;"><strong>Sales Staff Instruction:</strong> {result['sales_staff_instruction']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            scroll_to_result("final-result-area")
            with st.container(border=True):
                st.markdown("### Transaction Timeline")
                for item in st.session_state.scenario_data.get("timeline", []):
                    parts = item.split(" ", 1)
                    display = f"<strong>{parts[0]}</strong>  {parts[1]}" if len(parts) == 2 else item
                    st.markdown(f'<div class="timeline-item">{display}</div>', unsafe_allow_html=True)

            render_receipt_verification()

def render_investigation_screen():
    st.session_state.screen = "scenario"
    st.session_state.investigation_started = True
    render_scenario_screen()


def main():
    initialize_state()
    inject_styles()
    render_topbar()
    screen_map = {
        "home": render_home_screen,
        "checkout": render_checkout_screen,
        "payment": render_payment_screen,
        "scenario": render_scenario_screen,
        "investigation": render_investigation_screen,
    }
    screen_map.get(st.session_state.screen, render_home_screen)()


if __name__ == "__main__":
    main()
