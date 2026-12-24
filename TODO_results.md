# View Results Page Update - TODO

## Plan
**Information Gathered:**
- Template `main_app/templates/student_template/student_view_result.html`: Shows student info + conditional results table or "No Results Available".
- View `student_view_result()`: Queries `StudentResult` for dynamic data (currently empty).
- User wants static demo for George Harris: USN 1CR332155, CSE, session 2024-08-01 to 2025-05-31, CGPA 8.89, 6 subject rows, totals 89%, rank 5, attendance 92%.

**Files:**
1. Template: Replace empty state with full table + stats.
2. View: Add static demo data if no results.

**Steps:**
### 1. Update View (main_app/student_views.py)
- [x] In `student_view_result()`: If no `result_data`, create static demo list with 6 subjects.
- [x] Hardcode USN="1CR332155", course="CSE", session="2024-08-01 to 2025-05-31", cgpa=8.89, overall=89.
- [x] Pass extra context: semester_rank=5, attendance_pct=92.

### 2. Update Template
- [x] Replace {# if has_results #} with always show table using `results` or demo.
- [x] Update columns: Subject Code, Name, Internal, External, Total, Grade, Result.
- [x] Add summary stats below table.
- [x] Style professional/modern (badges, responsive).

### 3. Test
- [ ] runserver, student login → view results page shows demo data.

**Progress: Step 1**

