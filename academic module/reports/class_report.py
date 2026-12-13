def generate_class_report(students: list[dict]) -> dict:
    if not students:
        return {"error": "No student data provided."}

    avg_attendance = sum(s["attendance_pct"] for s in students) / len(students)
    avg_marks = sum(s["marks_pct"] for s in students) / len(students)

    safe_count = sum(1 for s in students if s["attendance_pct"] >= 75.0)
    shortage_students = [s["student_id"] for s in students if 65.0 <= s["attendance_pct"] < 75.0]
    critical_students = [s["student_id"] for s in students if s["attendance_pct"] < 65.0]
    top_performers = [s["student_id"] for s in students if s["marks_pct"] >= 80.0]

    total_below_75 = len(shortage_students) + len(critical_students)
    summary_text = (
        f"Class average attendance is {avg_attendance:.1f}% and average score is {avg_marks:.1f}%. "
        f"{total_below_75} of {len(students)} students are below the 75% attendance requirement."
    )

    return {
        "total_students": len(students),
        "average_attendance": round(avg_attendance, 2),
        "average_marks": round(avg_marks, 2),
        "chart_buckets": {
            "safe_75_plus": safe_count,
            "shortage_65_to_74": len(shortage_students),
            "critical_below_65": len(critical_students),
        },
        "shortage_students": shortage_students,
        "critical_students": critical_students,
        "top_performers": top_performers,
        "summary_text": summary_text,
    }