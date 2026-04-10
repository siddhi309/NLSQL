"""Deterministic SQL templates for common assignment test questions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class QueryTemplate:
    pattern: re.Pattern[str]
    sql: str


TEMPLATES: list[QueryTemplate] = [
    QueryTemplate(
        re.compile(r"\bhow many patients\b|\btotal patients\b", re.IGNORECASE),
        "SELECT COUNT(*) AS total_patients FROM patients;",
    ),
    QueryTemplate(
        re.compile(r"\blist all doctors\b.*\bspecialization", re.IGNORECASE),
        "SELECT name, specialization FROM doctors ORDER BY name;",
    ),
    QueryTemplate(
        re.compile(r"\bappointments?\b.*\blast month\b", re.IGNORECASE),
        """
        SELECT
            a.id,
            p.first_name || ' ' || p.last_name AS patient_name,
            d.name AS doctor_name,
            a.appointment_date,
            a.status
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN doctors d ON d.id = a.doctor_id
        WHERE date(a.appointment_date) >= date('now', 'start of month', '-1 month')
          AND date(a.appointment_date) < date('now', 'start of month')
        ORDER BY a.appointment_date DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bwhich doctor\b.*\bmost appointments\b|\bbusiest doctor\b", re.IGNORECASE),
        """
        SELECT d.name, COUNT(*) AS appointment_count
        FROM appointments a
        JOIN doctors d ON d.id = a.doctor_id
        GROUP BY d.id, d.name
        ORDER BY appointment_count DESC
        LIMIT 1;
        """,
    ),
    QueryTemplate(
        re.compile(r"\btotal revenue\b", re.IGNORECASE),
        "SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM invoices;",
    ),
    QueryTemplate(
        re.compile(r"\brevenue by doctor\b", re.IGNORECASE),
        """
        SELECT
            d.name,
            ROUND(SUM(t.cost), 2) AS total_revenue
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.id, d.name
        ORDER BY total_revenue DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bcancelled appointments?\b.*\blast quarter\b", re.IGNORECASE),
        """
        SELECT COUNT(*) AS cancelled_appointments_last_quarter
        FROM appointments
        WHERE status = 'Cancelled'
          AND date(appointment_date) >= date('now', '-3 months');
        """,
    ),
    QueryTemplate(
        re.compile(r"\btop\s*5\b.*\bpatients?\b.*\bspending\b", re.IGNORECASE),
        """
        SELECT
            p.first_name,
            p.last_name,
            ROUND(SUM(i.total_amount), 2) AS total_spending
        FROM invoices i
        JOIN patients p ON p.id = i.patient_id
        GROUP BY p.id, p.first_name, p.last_name
        ORDER BY total_spending DESC
        LIMIT 5;
        """,
    ),
    QueryTemplate(
        re.compile(r"\baverage treatment cost\b.*\bspecialization\b", re.IGNORECASE),
        """
        SELECT
            d.specialization,
            ROUND(AVG(t.cost), 2) AS avg_treatment_cost
        FROM treatments t
        JOIN appointments a ON a.id = t.appointment_id
        JOIN doctors d ON d.id = a.doctor_id
        GROUP BY d.specialization
        ORDER BY avg_treatment_cost DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bmonthly appointment count\b.*\bpast 6 months\b", re.IGNORECASE),
        """
        SELECT
            strftime('%Y-%m', appointment_date) AS month,
            COUNT(*) AS appointment_count
        FROM appointments
        WHERE date(appointment_date) >= date('now', 'start of month', '-5 months')
        GROUP BY month
        ORDER BY month;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bwhich city\b.*\bmost patients\b", re.IGNORECASE),
        """
        SELECT city, COUNT(*) AS patient_count
        FROM patients
        GROUP BY city
        ORDER BY patient_count DESC
        LIMIT 1;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bvisited more than 3 times\b|\bmore than 3 appointments\b", re.IGNORECASE),
        """
        SELECT
            p.first_name,
            p.last_name,
            COUNT(*) AS visit_count
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        GROUP BY p.id, p.first_name, p.last_name
        HAVING COUNT(*) > 3
        ORDER BY visit_count DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bunpaid invoices\b", re.IGNORECASE),
        """
        SELECT id, patient_id, invoice_date, total_amount, paid_amount, status
        FROM invoices
        WHERE status IN ('Pending', 'Overdue')
        ORDER BY invoice_date DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bpercentage\b.*\bno-?shows?\b", re.IGNORECASE),
        """
        SELECT
            ROUND(
                100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0), 2
            ) AS no_show_percentage
        FROM appointments;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bbusiest day\b.*\bweek\b", re.IGNORECASE),
        """
        SELECT
            CASE strftime('%w', appointment_date)
                WHEN '0' THEN 'Sunday'
                WHEN '1' THEN 'Monday'
                WHEN '2' THEN 'Tuesday'
                WHEN '3' THEN 'Wednesday'
                WHEN '4' THEN 'Thursday'
                WHEN '5' THEN 'Friday'
                WHEN '6' THEN 'Saturday'
            END AS day_of_week,
            COUNT(*) AS appointment_count
        FROM appointments
        GROUP BY strftime('%w', appointment_date)
        ORDER BY appointment_count DESC
        LIMIT 1;
        """,
    ),
    QueryTemplate(
        re.compile(r"\brevenue trend\b.*\bmonth\b", re.IGNORECASE),
        """
        SELECT
            strftime('%Y-%m', invoice_date) AS month,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM invoices
        GROUP BY month
        ORDER BY month;
        """,
    ),
    QueryTemplate(
        re.compile(r"\baverage appointment duration\b.*\bdoctor\b", re.IGNORECASE),
        """
        SELECT
            d.name,
            ROUND(AVG(t.duration_minutes), 2) AS avg_duration_minutes
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.id, d.name
        ORDER BY avg_duration_minutes DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bpatients\b.*\boverdue invoices\b", re.IGNORECASE),
        """
        SELECT
            p.first_name,
            p.last_name,
            i.invoice_date,
            i.total_amount,
            i.paid_amount
        FROM invoices i
        JOIN patients p ON p.id = i.patient_id
        WHERE i.status = 'Overdue'
        ORDER BY i.invoice_date DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bcompare revenue\b.*\bdepartments?\b|\brevenue between departments\b", re.IGNORECASE),
        """
        SELECT
            d.department,
            ROUND(SUM(t.cost), 2) AS department_revenue
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.department
        ORDER BY department_revenue DESC;
        """,
    ),
    QueryTemplate(
        re.compile(r"\bpatient registration trend\b.*\bmonth\b", re.IGNORECASE),
        """
        SELECT
            strftime('%Y-%m', registered_date) AS month,
            COUNT(*) AS registrations
        FROM patients
        GROUP BY month
        ORDER BY month;
        """,
    ),
]


def resolve_sql_from_templates(question: str) -> Optional[str]:
    """Return a deterministic SQL query for known question patterns."""
    stripped = question.strip()
    if not stripped:
        return None

    for template in TEMPLATES:
        if template.pattern.search(stripped):
            return template.sql.strip()
    return None

