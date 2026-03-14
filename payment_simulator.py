from datetime import datetime


def create_order(transaction_id, amount):
    return {
        "order_id": f"ORD-{transaction_id[-8:]}",
        "transaction_id": transaction_id,
        "amount": amount,
        "status": "CREATED",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "provider": "Pine Labs Sandbox",
    }


def get_order_status(transaction_id, scenario_name=None):
    status_map = {
        "Customer Network Failure": "FAILED",
        "POS Network Failure": "SUCCESS",
        "Gateway Delay": "PENDING",
        "Zombie Transaction": "SUCCESS",
    }
    return {
        "transaction_id": transaction_id,
        "status": status_map.get(scenario_name, "PENDING"),
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
