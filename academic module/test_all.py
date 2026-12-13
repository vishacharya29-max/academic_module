import unittest
from attendance.shortage_calculator import evaluate_attendance, generate_shortage_alerts
from results.results_calculator import calculate_sgpa
from reports.class_report import generate_class_report
from ai_analytics.risk_data_prep import prepare_risk_features


class TestAcademicModules(unittest.TestCase):
    def test_attendance_shortage_and_safe(self):
        shortage = evaluate_attendance(14, 20)
        self.assertEqual(shortage["percentage"], 70.0)
        self.assertEqual(shortage["status"], "Shortage")
        self.assertEqual(shortage["classes_needed_for_75"], 4)

        safe = evaluate_attendance(18, 20)
        self.assertEqual(safe["status"], "Safe")
        self.assertEqual(safe["classes_can_skip"], 4)

    def test_shortage_alerts(self):
        alerts = generate_shortage_alerts([
            {"student_id": "S101", "subject_code": "BCA301", "attended": 18, "total": 20},
            {"student_id": "S102", "subject_code": "BCA301", "attended": 12, "total": 20},
        ])
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["severity"], "Critical")

    def test_sgpa_calculation_and_validation(self):
        res = calculate_sgpa([
            {"code": "BCA301", "credits": 4, "internal": 45, "external": 46, "max_marks": 100},
            {"code": "BCA302", "credits": 4, "internal": 38, "external": 40, "max_marks": 100},
        ])
        self.assertEqual(res["sgpa"], 9.0)

        with self.assertRaises(ValueError):
            calculate_sgpa([{"code": "BCA303", "credits": 4, "internal": 60, "external": 50, "max_marks": 100}])

    def test_class_report_and_risk_prep(self):
        report = generate_class_report([
            {"student_id": "S101", "attendance_pct": 88.0, "marks_pct": 84.0},
            {"student_id": "S102", "attendance_pct": 62.0, "marks_pct": 45.0},
        ])
        self.assertEqual(report["chart_buckets"]["critical_below_65"], 1)

        risk = prepare_risk_features([
            {"student_id": "S102", "attendance_pct": 62.0, "last_30d_pct": 55.0, "ia1_pct": 48.0, "ia2_pct": 42.0, "shortage_subjects": 2}
        ])
        self.assertEqual(risk[0]["risk_label"], "High")


if __name__ == "__main__":
    unittest.main()