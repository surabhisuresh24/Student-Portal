import csv
from django.db import transaction
from portal.models import Exam, Student

csv_path = "students_backup_before_0013.csv"

def to_int(val):
    val = (val or "").strip()
    return int(val) if val.isdigit() else None

created_exams = 0
created_students = 0
updated_students = 0

with transaction.atomic():
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            # 1) Exam handling (old column was exam_name)
            exam_name = (row.get("exam_name") or "").strip() or "DEFAULT EXAM"

            exam, exam_created = Exam.objects.get_or_create(
                name=exam_name,
                defaults={
                    "show_in_hallticket": True,
                    "show_in_result": True,
                    "is_active": True,
                },
            )
            if exam_created:
                created_exams += 1

            # 2) Student handling
            roll = (row.get("roll_number") or "").strip()
            if not roll:
                continue  # skip rows without roll number

            student, stu_created = Student.objects.get_or_create(
                roll_number=roll,
                exam=exam,
            )
            if stu_created:
                created_students += 1
            else:
                updated_students += 1

            # basic fields
            student.student_name = row.get("student_name", "") or ""

            # batch – if your CSV has a "batch" column; otherwise this stays ""
            student.batch = row.get("batch", "") or ""

            # marks
            for i in range(1, 7):
                key = f"sub{i}"
                if key in row:
                    setattr(student, key, to_int(row.get(key)))

            student.total = to_int(row.get("total"))
            student.result = row.get("result", "") or ""

            # medium (old column name was 'mediam')
            medium_val = row.get("medium") or row.get("mediam") or ""
            student.medium = medium_val

            # hallticket details
            student.exam_address = row.get("exam_address", "") or ""
            student.mobile_number = row.get("mobile_number", "") or ""
            student.stud_address = row.get("stud_address", "") or ""

            student.save()

print("Import complete.")
print("New exams created:", created_exams)
print("New students created:", created_students)
print("Existing students updated:", updated_students)
