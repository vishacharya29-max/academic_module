def evaluate_attendance(attended: int, total: int) -> dict:
    if total < 0 or attended < 0 or attended > total:
        raise ValueError("Attended classes must be between 0 and total classes.")

    if total == 0:
        return {
            "percentage": 100.0,
            "status": "Safe",
            "classes_needed_for_75": 0,
            "classes_can_skip": 0,
            "early_warning": False,
        }

    pct = (attended / total) * 100
    pct_if_miss_2 = (attended / (total + 2)) * 100
    early_warning = pct >= 75.0 and pct_if_miss_2 < 75.0

    if pct >= 75.0:
        status = "Early Warning" if early_warning else "Safe"
        needed = 0
        can_skip = max(0, ((4 * attended) - (3 * total)) // 3)
    elif pct >= 65.0:
        status = "Shortage"
        needed = max(0, (3 * total) - (4 * attended))
        can_skip = 0
    else:
        status = "Critical"
        needed = max(0, (3 * total) - (4 * attended))
        can_skip = 0

    return {
        "percentage": round(pct, 2),
        "status": status,
        "classes_needed_for_75": needed,
        "classes_can_skip": can_skip,
        "early_warning": early_warning,
    }


def generate_shortage_alerts(student_records: list[dict]) -> list[dict]:
    """Generates push-notification payloads for v0.5.0 below-75% and early warnings."""
    alerts = []
    for record in student_records:
        eval_res = evaluate_attendance(record["attended"], record["total"])
        if eval_res["status"] != "Safe":
            alerts.append({
                "student_id": record["student_id"],
                "subject_code": record["subject_code"],
                "severity": eval_res["status"],
                "percentage": eval_res["percentage"],
                "classes_needed": eval_res["classes_needed_for_75"],
                "message": (
                    f"{record['subject_code']}: Attendance is {eval_res['percentage']}% "
                    f"({eval_res['status']}). Attend next {eval_res['classes_needed_for_75']} class(es) to reach 75%."
                ),
            })
    return alerts