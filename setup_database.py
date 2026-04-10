"""Create clinic.db schema and seed realistic dummy data."""

from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "clinic.db"
RANDOM_SEED = 42


FIRST_NAMES_MALE = [
    "Aarav",
    "Rohan",
    "Vikram",
    "Arjun",
    "Kabir",
    "Aditya",
    "Rahul",
    "Nikhil",
    "Siddharth",
    "Karan",
    "Mohit",
    "Varun",
    "Dev",
    "Ishaan",
    "Aman",
    "Harsh",
]

FIRST_NAMES_FEMALE = [
    "Aanya",
    "Priya",
    "Neha",
    "Isha",
    "Kavya",
    "Ananya",
    "Meera",
    "Pooja",
    "Riya",
    "Diya",
    "Sanya",
    "Naina",
    "Sneha",
    "Tara",
    "Sakshi",
    "Maya",
]

LAST_NAMES = [
    "Sharma",
    "Verma",
    "Gupta",
    "Kapoor",
    "Mehta",
    "Patel",
    "Reddy",
    "Iyer",
    "Khan",
    "Singh",
    "Bose",
    "Nair",
    "Jain",
    "Mishra",
    "Joshi",
    "Das",
]

CITIES = [
    "Mumbai",
    "Delhi",
    "Bengaluru",
    "Hyderabad",
    "Pune",
    "Chennai",
    "Kolkata",
    "Ahmedabad",
    "Jaipur",
    "Lucknow",
]

SPECIALIZATIONS = [
    "Dermatology",
    "Cardiology",
    "Orthopedics",
    "General",
    "Pediatrics",
]

TREATMENT_LIBRARY = {
    "Dermatology": [
        "Skin Allergy Treatment",
        "Acne Therapy",
        "Mole Removal",
        "Fungal Infection Care",
    ],
    "Cardiology": [
        "ECG Follow-up",
        "Hypertension Management",
        "Cardiac Risk Evaluation",
        "Cholesterol Therapy",
    ],
    "Orthopedics": [
        "Joint Pain Management",
        "Fracture Follow-up",
        "Physiotherapy Session",
        "Back Pain Procedure",
    ],
    "General": [
        "General Health Checkup",
        "Fever Treatment",
        "Infection Management",
        "Preventive Screening",
    ],
    "Pediatrics": [
        "Child Wellness Visit",
        "Vaccination Follow-up",
        "Pediatric Fever Treatment",
        "Growth Monitoring",
    ],
}


def random_date_within(days_back: int) -> date:
    today = date.today()
    delta = random.randint(0, days_back)
    return today - timedelta(days=delta)


def random_datetime_within(days_back: int) -> datetime:
    now = datetime.now()
    delta_days = random.randint(0, days_back)
    delta_minutes = random.randint(0, 24 * 60 - 1)
    return now - timedelta(days=delta_days, minutes=delta_minutes)


def maybe_null(value: str, null_probability: float) -> str | None:
    return None if random.random() < null_probability else value


def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        DROP TABLE IF EXISTS treatments;
        DROP TABLE IF EXISTS invoices;
        DROP TABLE IF EXISTS appointments;
        DROP TABLE IF EXISTS doctors;
        DROP TABLE IF EXISTS patients;

        CREATE TABLE patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            date_of_birth DATE,
            gender TEXT,
            city TEXT,
            registered_date DATE
        );

        CREATE TABLE doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            specialization TEXT,
            department TEXT,
            phone TEXT
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            doctor_id INTEGER,
            appointment_date DATETIME,
            status TEXT,
            notes TEXT,
            FOREIGN KEY(patient_id) REFERENCES patients(id),
            FOREIGN KEY(doctor_id) REFERENCES doctors(id)
        );

        CREATE TABLE treatments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER,
            treatment_name TEXT,
            cost REAL,
            duration_minutes INTEGER,
            FOREIGN KEY(appointment_id) REFERENCES appointments(id)
        );

        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            invoice_date DATE,
            total_amount REAL,
            paid_amount REAL,
            status TEXT,
            FOREIGN KEY(patient_id) REFERENCES patients(id)
        );
        """
    )


def seed_doctors(conn: sqlite3.Connection) -> list[int]:
    doctors: list[tuple[str, str, str, str]] = []
    department_map = {
        "Dermatology": "Skin Care",
        "Cardiology": "Heart Center",
        "Orthopedics": "Bone & Joint",
        "General": "General Medicine",
        "Pediatrics": "Child Care",
    }
    doctor_first_names = [
        "Ritika",
        "Amit",
        "Sonal",
        "Naveen",
        "Harpreet",
        "Ramesh",
        "Anita",
        "Deepak",
        "Kritika",
        "Manoj",
        "Arpita",
        "Suresh",
        "Bhavna",
        "Sanjay",
        "Pallavi",
    ]
    doctor_last_names = [
        "Menon",
        "Kulkarni",
        "Bhatia",
        "Agrawal",
        "Saxena",
        "Malhotra",
        "Chawla",
        "Narayanan",
        "Tiwari",
        "Dutta",
        "Pandey",
        "Chopra",
        "Bajaj",
        "Suri",
        "Thakur",
    ]

    idx = 0
    for specialization in SPECIALIZATIONS:
        for _ in range(3):
            full_name = f"Dr. {doctor_first_names[idx]} {doctor_last_names[idx]}"
            phone = f"+91-98{random.randint(10000000, 99999999)}"
            doctors.append(
                (full_name, specialization, department_map[specialization], phone)
            )
            idx += 1

    conn.executemany(
        """
        INSERT INTO doctors (name, specialization, department, phone)
        VALUES (?, ?, ?, ?)
        """,
        doctors,
    )
    rows = conn.execute("SELECT id FROM doctors ORDER BY id").fetchall()
    return [row[0] for row in rows]


def seed_patients(conn: sqlite3.Connection, count: int = 200) -> list[int]:
    patients: list[tuple[str, str, str | None, str | None, str, str, str, str]] = []

    for _ in range(count):
        gender = random.choice(["M", "F"])
        first_name = (
            random.choice(FIRST_NAMES_MALE)
            if gender == "M"
            else random.choice(FIRST_NAMES_FEMALE)
        )
        last_name = random.choice(LAST_NAMES)
        city = random.choice(CITIES)

        email_base = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}@mail.com"
        phone = f"+91-9{random.randint(100000000, 999999999)}"

        dob = date.today() - timedelta(days=random.randint(1 * 365, 85 * 365))
        registered = random_date_within(365)

        patients.append(
            (
                first_name,
                last_name,
                maybe_null(email_base, 0.16),
                maybe_null(phone, 0.14),
                dob.isoformat(),
                gender,
                city,
                registered.isoformat(),
            )
        )

    conn.executemany(
        """
        INSERT INTO patients (
            first_name, last_name, email, phone, date_of_birth, gender, city, registered_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        patients,
    )

    rows = conn.execute("SELECT id FROM patients ORDER BY id").fetchall()
    return [row[0] for row in rows]


def seed_appointments(
    conn: sqlite3.Connection,
    patient_ids: list[int],
    doctor_ids: list[int],
    count: int = 500,
) -> list[tuple[int, int, str]]:
    appointments: list[tuple[int, int, str, str, str | None]] = []

    # Skew patient distribution so some are repeat visitors.
    patient_weights = [random.uniform(0.2, 1.0) for _ in patient_ids]
    for i in range(min(45, len(patient_weights))):
        patient_weights[i] *= random.uniform(1.8, 3.5)

    # Skew doctor distribution to simulate popular doctors.
    doctor_weights = [random.uniform(0.6, 1.4) for _ in doctor_ids]
    for i in range(min(5, len(doctor_weights))):
        doctor_weights[i] *= random.uniform(1.5, 2.7)

    statuses = ["Scheduled", "Completed", "Cancelled", "No-Show"]
    status_weights = [0.18, 0.57, 0.17, 0.08]

    note_pool = [
        "Follow-up advised",
        "Patient requested evening slot",
        "Mild symptoms reported",
        "Needs lab report review",
        "Medication adjusted",
    ]

    for _ in range(count):
        patient_id = random.choices(patient_ids, weights=patient_weights, k=1)[0]
        doctor_id = random.choices(doctor_ids, weights=doctor_weights, k=1)[0]
        appt_date = random_datetime_within(365).strftime("%Y-%m-%d %H:%M:%S")
        status = random.choices(statuses, weights=status_weights, k=1)[0]
        notes = maybe_null(random.choice(note_pool), 0.28)
        appointments.append((patient_id, doctor_id, appt_date, status, notes))

    conn.executemany(
        """
        INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        appointments,
    )

    rows = conn.execute(
        "SELECT id, doctor_id, status FROM appointments ORDER BY id"
    ).fetchall()
    return [(row[0], row[1], row[2]) for row in rows]


def seed_treatments(
    conn: sqlite3.Connection,
    appointments: list[tuple[int, int, str]],
    count: int = 350,
) -> int:
    # Map doctor -> specialization once.
    doctor_specialization = {
        row[0]: row[1]
        for row in conn.execute("SELECT id, specialization FROM doctors").fetchall()
    }

    completed_appointments = [row for row in appointments if row[2] == "Completed"]
    if not completed_appointments:
        return 0

    treatments: list[tuple[int, str, float, int]] = []
    for _ in range(count):
        appointment_id, doctor_id, _ = random.choice(completed_appointments)
        specialization = doctor_specialization.get(doctor_id, "General")
        treatment_name = random.choice(TREATMENT_LIBRARY[specialization])
        cost = round(random.uniform(50, 5000), 2)
        duration = random.randint(15, 150)
        treatments.append((appointment_id, treatment_name, cost, duration))

    conn.executemany(
        """
        INSERT INTO treatments (appointment_id, treatment_name, cost, duration_minutes)
        VALUES (?, ?, ?, ?)
        """,
        treatments,
    )
    return len(treatments)


def seed_invoices(conn: sqlite3.Connection, patient_ids: list[int], count: int = 300) -> int:
    invoices: list[tuple[int, str, float, float, str]] = []
    statuses = ["Paid", "Pending", "Overdue"]
    status_weights = [0.60, 0.25, 0.15]

    for _ in range(count):
        patient_id = random.choice(patient_ids)
        invoice_date = random_date_within(365).isoformat()
        total_amount = round(random.uniform(120, 7000), 2)
        status = random.choices(statuses, weights=status_weights, k=1)[0]

        if status == "Paid":
            paid_amount = total_amount
        elif status == "Pending":
            paid_amount = round(total_amount * random.uniform(0.15, 0.9), 2)
        else:
            paid_amount = round(total_amount * random.uniform(0.0, 0.4), 2)

        invoices.append((patient_id, invoice_date, total_amount, paid_amount, status))

    conn.executemany(
        """
        INSERT INTO invoices (patient_id, invoice_date, total_amount, paid_amount, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        invoices,
    )
    return len(invoices)


def main() -> None:
    random.seed(RANDOM_SEED)

    conn = sqlite3.connect(DB_PATH)
    try:
        create_schema(conn)

        doctor_ids = seed_doctors(conn)
        patient_ids = seed_patients(conn, count=200)
        appointments = seed_appointments(conn, patient_ids, doctor_ids, count=500)
        treatment_count = seed_treatments(conn, appointments, count=350)
        invoice_count = seed_invoices(conn, patient_ids, count=300)

        conn.commit()

        summary = (
            f"Created {len(patient_ids)} patients, {len(doctor_ids)} doctors, "
            f"{len(appointments)} appointments, {treatment_count} treatments, "
            f"{invoice_count} invoices in {DB_PATH.name}"
        )
        print(summary)
    finally:
        conn.close()


if __name__ == "__main__":
    main()

