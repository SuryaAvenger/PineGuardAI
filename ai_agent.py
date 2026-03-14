def investigate_payment(transaction_data, evidence=None):
    scenario = transaction_data.get("scenario", "")
    evidence = evidence or {}

    result = {
        "transaction_outcome": "INCONCLUSIVE",
        "confidence_score": 70,
        "reason": "Signals are mixed and need more confirmation.",
        "sales_staff_instruction": (
            "Ask the customer to wait 20-30 seconds for confirmation before retrying payment."
        ),
    }

    if scenario == "POS Network Failure":
        result = {
            "transaction_outcome": "PAYMENT SUCCESS",
            "confidence_score": 92,
            "reason": "Gateway shows success while the POS failed due to a local network issue.",
            "sales_staff_instruction": (
                "Allow the customer to take the goods. No additional payment is required."
            ),
        }
    elif scenario == "Customer Network Failure":
        result = {
            "transaction_outcome": "PAYMENT FAILED",
            "confidence_score": 90,
            "reason": "Payment did not reach the gateway and the customer session failed before completion.",
            "sales_staff_instruction": (
                "Ask the customer to retry payment. If the customer sees a debit, inform them that the amount "
                "will be automatically refunded because it did not reach the merchant account."
            ),
        }
    elif scenario == "Gateway Delay":
        result = {
            "transaction_outcome": "INCONCLUSIVE",
            "confidence_score": 76,
            "reason": "The gateway is still pending and the POS timeout occurred before final confirmation.",
            "sales_staff_instruction": (
                "Ask the customer to wait 20-30 seconds for confirmation before retrying payment."
            ),
        }
    elif scenario == "Zombie Transaction":
        result = {
            "transaction_outcome": "DUPLICATE PAYMENT RISK",
            "confidence_score": 88,
            "reason": "The gateway later marked the transaction successful after the POS failed, creating duplicate collection risk.",
            "sales_staff_instruction": (
                "Do not collect payment again immediately. Verify the settled transaction and proceed with the sale once only."
            ),
        }

    manual_amount = str(evidence.get("manual_amount", "")).strip()
    parsed_amount = str(evidence.get("ocr_amount", "")).strip()
    has_evidence = any(
        str(evidence.get(key, "")).strip()
        for key in ("manual_utr", "manual_timestamp", "manual_amount", "ocr_text", "uploaded_filename")
    )

    if has_evidence:
        result["confidence_score"] = min(result["confidence_score"] + 3, 99)

    if scenario == "POS Network Failure" and (manual_amount or parsed_amount):
        txn_amount = str(transaction_data.get("amount", "")).strip()
        if txn_amount in {manual_amount, parsed_amount}:
            result["confidence_score"] = min(result["confidence_score"] + 2, 99)
            result["reason"] += " Customer evidence amount matches the POS bill."

    return result
