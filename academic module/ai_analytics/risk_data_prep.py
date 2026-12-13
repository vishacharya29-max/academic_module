def prepare_risk_features(records: list[dict]) -> list[dict]:
    prepared = []
    for r in records:
        ia_trend = r["ia2_pct"] - r["ia1_pct"]
        ia_avg = (r["ia1_pct"] + r["ia2_pct"]) / 2
        attendance_drop = r["last_30d_pct"] - r["attendance_pct"]

        # Performance tier for v0.10.0 reporting
        if r["attendance_pct"] >= 85.0 and ia_avg >= 75.0:
            performance_tier = "High-Performing"
        elif r["attendance_pct"] < 75.0 or ia_avg < 50.0:
            performance_tier = "Support-Needed"
        else:
            performance_tier = "Average"

        # Risk label for v0.11.0 Role 4 ML training & mentor matching
        if r["attendance_pct"] < 65.0 or (r["attendance_pct"] < 75.0 and ia_avg < 50.0):
            risk_label = "High"
        elif r["attendance_pct"] < 75.0 or ia_trend <= -10.0:
            risk_label = "Medium"
        else:
            risk_label = "Low"

        prepared.append({
            "student_id": r["student_id"],
            "attendance_pct": r["attendance_pct"],
            "last_30d_pct": r["last_30d_pct"],
            "attendance_drop": round(attendance_drop, 2),
            "ia_avg_pct": round(ia_avg, 2),
            "ia_trend": round(ia_trend, 2),
            "shortage_subjects": r["shortage_subjects"],
            "performance_tier": performance_tier,
            "risk_label": risk_label,
        })

    return prepared