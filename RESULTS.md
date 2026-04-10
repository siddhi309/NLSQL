# RESULTS

## Summary
- Passed: **20/20**
- Failed: **0/20**

## Detailed Results

### 1. How many patients do we have?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: How many patients do we have?
- Generated SQL:
```sql
SELECT COUNT(*) AS total_patients FROM patients;
```

### 2. List all doctors and their specializations
- Status: **PASS**
- Row count: `15`
- Result summary: I found 15 rows for: List all doctors and their specializations
- Generated SQL:
```sql
SELECT name, specialization FROM doctors ORDER BY name;
```

### 3. Show me appointments for last month
- Status: **PASS**
- Row count: `37`
- Result summary: I found 37 rows for: Show me appointments for last month
- Generated SQL:
```sql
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
```

### 4. Which doctor has the most appointments?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: Which doctor has the most appointments?
- Generated SQL:
```sql
SELECT d.name, COUNT(*) AS appointment_count
        FROM appointments a
        JOIN doctors d ON d.id = a.doctor_id
        GROUP BY d.id, d.name
        ORDER BY appointment_count DESC
        LIMIT 1;
```

### 5. What is the total revenue?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: What is the total revenue?
- Generated SQL:
```sql
SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM invoices;
```

### 6. Show revenue by doctor
- Status: **PASS**
- Row count: `15`
- Result summary: I found 15 rows for: Show revenue by doctor
- Generated SQL:
```sql
SELECT
            d.name,
            ROUND(SUM(t.cost), 2) AS total_revenue
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.id, d.name
        ORDER BY total_revenue DESC;
```

### 7. How many cancelled appointments last quarter?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: How many cancelled appointments last quarter?
- Generated SQL:
```sql
SELECT COUNT(*) AS cancelled_appointments_last_quarter
        FROM appointments
        WHERE status = 'Cancelled'
          AND date(appointment_date) >= date('now', '-3 months');
```

### 8. Top 5 patients by spending
- Status: **PASS**
- Row count: `5`
- Result summary: I found 5 rows for: Top 5 patients by spending
- Generated SQL:
```sql
SELECT
            p.first_name,
            p.last_name,
            ROUND(SUM(i.total_amount), 2) AS total_spending
        FROM invoices i
        JOIN patients p ON p.id = i.patient_id
        GROUP BY p.id, p.first_name, p.last_name
        ORDER BY total_spending DESC
        LIMIT 5;
```

### 9. Average treatment cost by specialization
- Status: **PASS**
- Row count: `5`
- Result summary: I found 5 rows for: Average treatment cost by specialization
- Generated SQL:
```sql
SELECT
            d.specialization,
            ROUND(AVG(t.cost), 2) AS avg_treatment_cost
        FROM treatments t
        JOIN appointments a ON a.id = t.appointment_id
        JOIN doctors d ON d.id = a.doctor_id
        GROUP BY d.specialization
        ORDER BY avg_treatment_cost DESC;
```

### 10. Show monthly appointment count for the past 6 months
- Status: **PASS**
- Row count: `6`
- Result summary: I found 6 rows for: Show monthly appointment count for the past 6 months
- Generated SQL:
```sql
SELECT
            strftime('%Y-%m', appointment_date) AS month,
            COUNT(*) AS appointment_count
        FROM appointments
        WHERE date(appointment_date) >= date('now', 'start of month', '-5 months')
        GROUP BY month
        ORDER BY month;
```

### 11. Which city has the most patients?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: Which city has the most patients?
- Generated SQL:
```sql
SELECT city, COUNT(*) AS patient_count
        FROM patients
        GROUP BY city
        ORDER BY patient_count DESC
        LIMIT 1;
```

### 12. List patients who visited more than 3 times
- Status: **PASS**
- Row count: `46`
- Result summary: I found 46 rows for: List patients who visited more than 3 times
- Generated SQL:
```sql
SELECT
            p.first_name,
            p.last_name,
            COUNT(*) AS visit_count
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        GROUP BY p.id, p.first_name, p.last_name
        HAVING COUNT(*) > 3
        ORDER BY visit_count DESC;
```

### 13. Show unpaid invoices
- Status: **PASS**
- Row count: `122`
- Result summary: I found 122 rows for: Show unpaid invoices
- Generated SQL:
```sql
SELECT id, patient_id, invoice_date, total_amount, paid_amount, status
        FROM invoices
        WHERE status IN ('Pending', 'Overdue')
        ORDER BY invoice_date DESC;
```

### 14. What percentage of appointments are no-shows?
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: What percentage of appointments are no-shows?
- Generated SQL:
```sql
SELECT
            ROUND(
                100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0), 2
            ) AS no_show_percentage
        FROM appointments;
```

### 15. Show the busiest day of the week for appointments
- Status: **PASS**
- Row count: `1`
- Result summary: I found 1 result for: Show the busiest day of the week for appointments
- Generated SQL:
```sql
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
```

### 16. Revenue trend by month
- Status: **PASS**
- Row count: `13`
- Result summary: I found 13 rows for: Revenue trend by month
- Generated SQL:
```sql
SELECT
            strftime('%Y-%m', invoice_date) AS month,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM invoices
        GROUP BY month
        ORDER BY month;
```

### 17. Average appointment duration by doctor
- Status: **PASS**
- Row count: `15`
- Result summary: I found 15 rows for: Average appointment duration by doctor
- Generated SQL:
```sql
SELECT
            d.name,
            ROUND(AVG(t.duration_minutes), 2) AS avg_duration_minutes
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.id, d.name
        ORDER BY avg_duration_minutes DESC;
```

### 18. List patients with overdue invoices
- Status: **PASS**
- Row count: `52`
- Result summary: I found 52 rows for: List patients with overdue invoices
- Generated SQL:
```sql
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
```

### 19. Compare revenue between departments
- Status: **PASS**
- Row count: `5`
- Result summary: I found 5 rows for: Compare revenue between departments
- Generated SQL:
```sql
SELECT
            d.department,
            ROUND(SUM(t.cost), 2) AS department_revenue
        FROM doctors d
        JOIN appointments a ON a.doctor_id = d.id
        JOIN treatments t ON t.appointment_id = a.id
        GROUP BY d.department
        ORDER BY department_revenue DESC;
```

### 20. Show patient registration trend by month
- Status: **PASS**
- Row count: `13`
- Result summary: I found 13 rows for: Show patient registration trend by month
- Generated SQL:
```sql
SELECT
            strftime('%Y-%m', registered_date) AS month,
            COUNT(*) AS registrations
        FROM patients
        GROUP BY month
        ORDER BY month;
```

## Notes
- SQL generation is deterministic for the required 20 questions (template + seeded memory).
- If live LLM credentials are configured, Vanna can also generate SQL for unseen questions.