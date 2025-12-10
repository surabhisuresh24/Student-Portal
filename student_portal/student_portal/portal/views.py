import csv

from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import get_template

from .forms import LoginForm
from .models import Student, Exam

# Try to import WeasyPrint safely (for PDF hallticket)
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError):
    HTML = None
    WEASYPRINT_AVAILABLE = False


# ----------------- AUTH / LOGIN ----------------- #

def student_login(request):
    """
    Student login using roll number + captcha.

    We keep CSRF protection enabled (Django default) and
    store roll_number + student_name in the session.
    """
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            roll_number = form.cleaned_data["roll_number"]

            student = Student.objects.filter(roll_number=roll_number).first()
            if student:
                # store basic info in session
                request.session["roll_number"] = roll_number
                request.session["student_name"] = student.student_name
                request.session.set_expiry(3600)  # 1 hour session

                return redirect("student_dashboard")
            else:
                # invalid roll number (captcha was correct if we get here)
                return render(
                    request,
                    "portal/login.html",
                    {
                        "form": form,
                        "error": "Invalid Roll Number or Captcha",
                    },
                )
        else:
            # form (including captcha) invalid
            return render(
                request,
                "portal/login.html",
                {
                    "form": form,
                    "error": "Invalid Roll Number or Captcha",
                },
            )

    # GET request
    form = LoginForm()
    return render(request, "portal/login.html", {"form": form})


def student_logout(request):
    """
    Simple logout – clears the student session and redirects to login.
    """
    request.session.flush()
    return redirect("student_login")


# ----------------- DASHBOARD ----------------- #

def student_dashboard(request):
    """
    Dashboard: shows only the exams that this roll number has
    hallticket and/or result data for.
    """
    roll_number = request.session.get("roll_number")
    student_name = request.session.get("student_name")

    if not roll_number:
        return redirect("student_login")

    # Exams that have hallticket data for this roll number
    hallticket_exams = (
        Exam.objects.filter(
            show_in_hallticket=True,
            is_active=True,
            # reverse FK name is "students" (related_name on Student.exam)
            students__roll_number=roll_number,
        )
        .distinct()
        .order_by("name")
    )

    # Exams that have result data for this roll number
    result_exams = (
        Exam.objects.filter(
            show_in_result=True,
            is_active=True,
            students__roll_number=roll_number,
            students__total__isnull=False,
        )
        .distinct()
        .order_by("name")
    )

    return render(
        request,
        "portal/dashboard.html",
        {
            "student_name": student_name,
            "roll_number": roll_number,
            "hallticket_exams": hallticket_exams,
            "result_exams": result_exams,
        },
    )


# ----------------- RESULTS ----------------- #

def view_result(request, exam_id):
    """
    Show the result page for a specific exam for the logged-in roll number.
    """
    roll_number = request.session.get("roll_number")
    if not roll_number:
        return redirect("student_login")

    exam = get_object_or_404(Exam, pk=exam_id, show_in_result=True, is_active=True)
    student = get_object_or_404(Student, roll_number=roll_number, exam=exam)

    return render(
        request,
        "portal/result.html",
        {
            "student": student,
            "exam": exam,
        },
    )


def download_result(request, exam_id):
    """
    Download-style result view (HTML) for a specific exam.
    Uses cma_us.html template design.
    """
    roll_number = request.session.get("roll_number")
    if not roll_number:
        return redirect("student_login")

    exam = get_object_or_404(Exam, pk=exam_id, show_in_result=True, is_active=True)
    student = get_object_or_404(Student, roll_number=roll_number, exam=exam)

    return render(
        request,
        "portal/cma_us.html",
        {
            "student": student,
            "exam": exam,
        },
    )


# ----------------- HALLTICKETS ----------------- #

def download_hallticket(request, exam_id):
    """
    Show hallticket HTML page for a specific exam for the current roll number.
    """
    roll_number = request.session.get("roll_number")
    if not roll_number:
        return redirect("student_login")

    exam = get_object_or_404(Exam, pk=exam_id, show_in_hallticket=True, is_active=True)
    student = get_object_or_404(Student, roll_number=roll_number, exam=exam)

    exam_address_parts = student.exam_address.split(",") if student.exam_address else []
    city = exam_address_parts[0] if exam_address_parts else ""

    return render(
        request,
        "portal/hallticket.html",
        {
            "student": student,
            "exam": exam,
            "city": city,
        },
    )


def generate_hallticket_pdf(request, exam_id):
    """
    Generate hallticket as a PDF (using WeasyPrint if available).
    """
    roll_number = request.session.get("roll_number")
    if not roll_number:
        return redirect("student_login")

    if not WEASYPRINT_AVAILABLE or HTML is None:
        return HttpResponse(
            "PDF generation is temporarily unavailable on this server "
            "(WeasyPrint dependencies not installed).",
            status=503,
        )

    exam = get_object_or_404(Exam, pk=exam_id, show_in_hallticket=True, is_active=True)
    student = get_object_or_404(Student, roll_number=roll_number, exam=exam)

    exam_address_parts = student.exam_address.split(",") if student.exam_address else []
    city = exam_address_parts[0] if exam_address_parts else ""

    template = get_template("portal/hallticket.html")
    html_content = template.render({"student": student, "exam": exam, "city": city})

    pdf_file = HTML(string=html_content).write_pdf()
    response = HttpResponse(pdf_file, content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="hallticket_{student.roll_number}.pdf"'
    )
    return response


# ----------------- BULK UPLOAD (legacy helpers) ----------------- #

def bulk_upload_results(request):
    """
    Legacy bulk upload (not scoped per Exam). Kept so existing URLs keep working.
    Recommended: use the per-exam bulk upload from admin instead.
    """
    if request.method == "POST":
        csv_file = request.FILES["file"]
        decoded_file = csv_file.read().decode("utf-8").splitlines()
        reader = csv.DictReader(decoded_file)

        for row in reader:
            student, created = Student.objects.get_or_create(
                roll_number=row["roll_number"]
            )
            student.student_name = row.get("student_name", "")

            # optional medium column (supports both 'medium' and old 'mediam')
            medium_val = row.get("medium") or row.get("mediam")
            if medium_val:
                student.medium = medium_val

            # If you want to attach to a specific Exam here, you’d need exam_id.
            total_val = row.get("total")
            student.total = int(total_val) if total_val and total_val.isdigit() else 0
            student.result = row.get("result", "")
            student.save()

        return redirect("/admin/")

    return render(request, "portal/bulk_upload_results.html")


def bulk_upload_halltickets(request):
    """
    Legacy bulk upload (not scoped per Exam). Kept so existing URLs keep working.
    """
    if request.method == "POST":
        csv_file = request.FILES["file"]
        decoded_file = csv_file.read().decode("utf-8").splitlines()
        reader = csv.DictReader(decoded_file)

        for row in reader:
            student, created = Student.objects.get_or_create(
                roll_number=row["roll_number"]
            )
            student.student_name = row.get("student_name", "")
            student.exam_address = row.get("exam_address", "")

            # optional medium column (supports both 'medium' and old 'mediam')
            medium_val = row.get("medium") or row.get("mediam")
            if medium_val:
                student.medium = medium_val

            student.mobile_number = row.get("mobile_number", "")
            student.stud_address = row.get("stud_address", "")
            student.save()

        return redirect("/admin/")

    return render(request, "portal/bulk_upload_halltickets.html")
