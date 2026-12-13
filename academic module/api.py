import json
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from attendance.shortage_calculator import evaluate_attendance, generate_shortage_alerts
from results.results_calculator import calculate_sgpa
from reports.class_report import generate_class_report
from ai_analytics.risk_data_prep import prepare_risk_features

app = FastAPI(title="Role 3 Academic Management API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = "database.json"

DEFAULT_DATA = {
    "students": {
        "S101": {
            "name": "Asha",
            "attendance": {
                "BCA301": {"name": "AI & ML", "attended": 18, "total": 20},
                "BCA302": {"name": "DBMS", "attended": 17, "total": 20},
            },
            "marks": {
                "BCA301": {"name": "AI & ML", "credits": 4, "internal": 44, "external": 46, "max_marks": 100},
                "BCA302": {"name": "DBMS", "credits": 4, "internal": 38, "external": 40, "max_marks": 100},
            },
        },
        "S102": {
            "name": "Rohan",
            "attendance": {
                "BCA301": {"name": "AI & ML", "attended": 14, "total": 20},
                "BCA302": {"name": "DBMS", "attended": 12, "total": 20},
            },
            "marks": {
                "BCA301": {"name": "AI & ML", "credits": 4, "internal": 24, "external": 26, "max_marks": 100},
                "BCA302": {"name": "DBMS", "credits": 4, "internal": 20, "external": 25, "max_marks": 100},
            },
        },
        "S103": {
            "name": "Kavya",
            "attendance": {
                "BCA301": {"name": "AI & ML", "attended": 15, "total": 20},
                "BCA302": {"name": "DBMS", "attended": 19, "total": 20},
            },
            "marks": {
                "BCA301": {"name": "AI & ML", "credits": 4, "internal": 40, "external": 42, "max_marks": 100},
                "BCA302": {"name": "DBMS", "credits": 4, "internal": 45, "external": 47, "max_marks": 100},
            },
        },
    }
}


def load_db() -> dict:
    if not os.path.exists(DB_FILE):
        save_db(DEFAULT_DATA)
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(data: dict) -> None:
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class StaffAttendanceEntry(BaseModel):
    student_id: str
    present: bool


class StaffAttendanceBatch(BaseModel):
    subject_code: str
    records: list[StaffAttendanceEntry]


class StaffMarksUpload(BaseModel):
    student_id: str
    subject_code: str
    internal: float
    external: float
    max_marks: float = 100.0


@app.get("/")
def home():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return {"message": "index.html not found in folder"}


# 1. STAFF: Mark class attendance (auto-updates student records)
@app.post("/staff/mark-attendance")
def staff_mark_attendance(payload: StaffAttendanceBatch):
    db = load_db()
    for entry in payload.records:
        student = db["students"].get(entry.student_id)
        if not student:
            continue
        subj = student["attendance"].get(payload.subject_code)
        if not subj:
            continue
        subj["total"] += 1
        if entry.present:
            subj["attended"] += 1
    save_db(db)
    return {"message": f"Attendance saved for {payload.subject_code}. Student dashboards updated."}


# 2. STAFF: Upload student marks (validates & auto-updates student SGPA)
@app.post("/staff/upload-marks")
def staff_upload_marks(payload: StaffMarksUpload):
    if payload.internal < 0 or payload.external < 0 or (payload.internal + payload.external) > payload.max_marks:
        raise HTTPException(status_code=400, detail="Invalid marks: must be between 0 and max marks.")

    db = load_db()
    student = db["students"].get(payload.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    subj = student["marks"].get(payload.subject_code)
    if not subj:
        raise HTTPException(status_code=404, detail="Subject not found.")

    subj["internal"] = payload.internal
    subj["external"] = payload.external
    subj["max_marks"] = payload.max_marks
    save_db(db)
    return {"message": f"Marks uploaded for {student['name']} ({payload.subject_code})."}


# 3. STUDENT: Auto-updated dashboard data (read-only for students)
@app.get("/student/{student_id}/dashboard")
def get_student_dashboard(student_id: str):
    db = load_db()
    student = db["students"].get(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    attendance_list = []
    alert_inputs = []
    for code, info in student["attendance"].items():
        eval_res = evaluate_attendance(info["attended"], info["total"])
        attendance_list.append({
            "subject_code": code,
            "subject_name": info["name"],
            "attended": info["attended"],
            "total": info["total"],
            **eval_res,
        })
        alert_inputs.append({
            "student_id": student_id,
            "subject_code": code,
            "attended": info["attended"],
            "total": info["total"],
        })

    alerts = generate_shortage_alerts(alert_inputs)

    subject_inputs = [
        {
            "code": code,
            "credits": m["credits"],
            "internal": m["internal"],
            "external": m["external"],
            "max_marks": m.get("max_marks", 100.0),
        }
        for code, m in student["marks"].items()
    ]
    sgpa_data = calculate_sgpa(subject_inputs)
    for item in sgpa_data["subject_results"]:
        item["subject_name"] = student["marks"][item["code"]]["name"]

    return {
        "student_id": student_id,
        "name": student["name"],
        "attendance": attendance_list,
        "alerts": alerts,
        "results": sgpa_data,
    }


# 4. CLASS REPORT & AI RISK SUMMARY (v0.10.0 & v0.11.0)
@app.get("/reports/overview")
def get_class_overview():
    db = load_db()
    class_rows = []
    risk_rows = []

    for sid, sdata in db["students"].items():
        att_vals = [
            (v["attended"] / v["total"]) * 100 if v["total"] > 0 else 100.0
            for v in sdata["attendance"].values()
        ]
        avg_att = sum(att_vals) / len(att_vals)
        shortage_cnt = sum(1 for pct in att_vals if pct < 75.0)

        mark_vals = [
            ((m["internal"] + m["external"]) / m.get("max_marks", 100.0)) * 100
            for m in sdata["marks"].values()
        ]
        avg_mrk = sum(mark_vals) / len(mark_vals)

        class_rows.append({
            "student_id": sid,
            "attendance_pct": round(avg_att, 2),
            "marks_pct": round(avg_mrk, 2),
        })
        risk_rows.append({
            "student_id": sid,
            "attendance_pct": round(avg_att, 2),
            "last_30d_pct": round(max(0.0, avg_att - 4.0), 2),
            "ia1_pct": round(avg_mrk + 3.0, 2),
            "ia2_pct": round(avg_mrk, 2),
            "shortage_subjects": shortage_cnt,
        })

    return {
        "students_list": [{"id": k, "name": v["name"]} for k, v in db["students"].items()],
        "report": generate_class_report(class_rows),
        "ai_risk": prepare_risk_features(risk_rows),
    }