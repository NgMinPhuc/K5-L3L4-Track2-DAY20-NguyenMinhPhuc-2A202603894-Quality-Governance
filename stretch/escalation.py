from datetime import timedelta

from lib.clock import parse_utc, utc


def validate_raci(change_raci: dict) -> dict:
    """Nhận {vai_trò: "A"|"R"|"C"|"I"}. Trả {"valid": bool, "accountable": tên vai trò A hoặc None}.
    Hợp lệ khi có đúng một A và ít nhất một R.
    """
    roles = change_raci.values()
    accountable = [role for role, duty in change_raci.items() if duty == "A"]
    valid = len(accountable) == 1 and "R" in roles and all(duty in ("A", "R", "C", "I") for duty in roles)
    return {"valid": valid, "accountable": accountable[0] if valid else None}


def escalation_decision(incident: dict, charter: dict) -> dict:
    """Áp charter cho một sự cố. Trả dict gồm:
    incident_id; decider và exception_approver theo severity; respond_by = detected_at + respond_minutes
    (ISO UTC, hậu tố Z); notify = id consumer đọc ít nhất một cột bị ảnh hưởng, sắp theo id;
    consulted = các vai trò "C" trong change_raci, sắp theo tên;
    evidence = ["results/gate.json", "results/ci/summary.json", "results/lineage/full/events.jsonl"].
    Severity không có trong charter thì báo ValueError.

    Khi bị kẹt, xem Track 5 Ngày 2 (charter) và Ngày 5 (leo thang).
    """
    severity = incident["severity"]
    escalation = next((row for row in charter["escalation"] if row["severity"] == severity), None)
    if escalation is None:
        raise ValueError(f"Severity không có trong charter: {severity}")
    affected = set(incident["columns"])
    deadline = parse_utc(incident["detected_at"]) + timedelta(minutes=escalation["respond_minutes"])
    return {
        "incident_id": incident["id"],
        "decider": escalation["decider"],
        "exception_approver": escalation["exception_approver"],
        "respond_by": utc(deadline),
        "notify": sorted({row["id"] for row in charter["consumers"] if affected.intersection(row["columns"])}),
        "consulted": sorted(role for role, value in charter["change_raci"].items() if value == "C"),
        "evidence": ["results/gate.json", "results/ci/summary.json", "results/lineage/full/events.jsonl"],
    }
