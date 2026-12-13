def get_grade_point(percentage: float) -> tuple[int, str]:
    if percentage >= 90:
        return 10, "O"
    elif percentage >= 80:
        return 9, "A+"
    elif percentage >= 70:
        return 8, "A"
    elif percentage >= 60:
        return 7, "B+"
    elif percentage >= 55:
        return 6, "B"
    elif percentage >= 50:
        return 5, "C"
    elif percentage >= 40:
        return 4, "P"
    return 0, "F"


def calculate_sgpa(subjects: list[dict]) -> dict:
    if not subjects:
        return {"sgpa": 0.0, "total_credits": 0, "subject_results": []}

    total_credits = 0
    weighted_points = 0
    subject_results = []

    for sub in subjects:
        internal = sub["internal"]
        external = sub["external"]
        max_marks = sub.get("max_marks", 100)
        credits = sub["credits"]

        if internal < 0 or external < 0 or (internal + external) > max_marks:
            raise ValueError(f"Invalid marks entered for subject {sub['code']}.")

        total = internal + external
        pct = (total / max_marks) * 100
        gp, grade = get_grade_point(pct)

        total_credits += credits
        weighted_points += gp * credits

        subject_results.append({
            "code": sub["code"],
            "total": total,
            "max_marks": max_marks,
            "percentage": round(pct, 2),
            "grade": grade,
            "grade_point": gp,
        })

    sgpa = round(weighted_points / total_credits, 2) if total_credits > 0 else 0.0
    return {
        "sgpa": sgpa,
        "total_credits": total_credits,
        "subject_results": subject_results,
    }