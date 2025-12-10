import csv

from django.contrib import admin
from django.urls import path, reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.html import format_html
from django.http import HttpResponse

from .models import Student, Exam, HallTicketExam, ResultExam


# Simple branding for admin
admin.site.site_header = "Lakshya Student Portal Admin"
admin.site.site_title = "Lakshya Student Portal"
admin.site.index_title = "Portal Management"


# -------------------- Student Admin -------------------- #

class StudentAdmin(admin.ModelAdmin):
    """
    Main student listing for academics team.
    """
    list_display = (
        'roll_number',
        'student_name',
        'exam',
        'batch',
        'total',
        'result',
        'medium',          # <- updated
        'mobile_number',
    )
    list_display_links = ('roll_number', 'student_name')

    search_fields = (
        'roll_number',
        'student_name',
        'exam__name',
        'batch',
        'mobile_number',
        'medium',          # <- updated
    )

    list_filter = (
        'exam',
        'batch',
        'result',
        'medium',          # <- updated
    )

    list_per_page = 50
    ordering = ('exam__name', 'batch', 'roll_number')
    list_select_related = ('exam',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('roll_number', 'student_name', 'exam', 'batch')
        }),
        ('Hallticket Details', {
            'fields': ('medium', 'exam_address', 'mobile_number', 'stud_address')
        }),
        ('Result Details', {
            'fields': (
                'sub1',
                'sub2',
                'sub3',
                'sub4',
                'sub5',
                'sub6',
                'total',
                'result',
            )
        }),
    )

    # single clean action
    actions = ['export_selected_csv']

    def export_selected_csv(self, request, queryset):
        """
        Export SELECTED students as CSV.
        Header uses 'medium'.
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="students_export.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'roll_number',
            'student_name',
            'exam_name',
            'batch',
            'medium',
            'exam_address',
            'mobile_number',
            'stud_address',
            'sub1',
            'sub2',
            'sub3',
            'sub4',
            'sub5',
            'sub6',
            'total',
            'result',
        ])

        for s in queryset.select_related('exam'):
            writer.writerow([
                s.roll_number,
                s.student_name,
                s.exam.name if s.exam else '',
                s.batch or '',
                s.medium or '',
                s.exam_address or '',
                s.mobile_number or '',
                s.stud_address or '',
                s.sub1 if s.sub1 is not None else '',
                s.sub2 if s.sub2 is not None else '',
                s.sub3 if s.sub3 is not None else '',
                s.sub4 if s.sub4 is not None else '',
                s.sub5 if s.sub5 is not None else '',
                s.sub6 if s.sub6 is not None else '',
                s.total if s.total is not None else '',
                s.result or '',
            ])

        return response

    export_selected_csv.short_description = "Export selected as CSV"


# -------------------- Hallticket Exams Admin -------------------- #

class HallTicketExamAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'upload_halltickets_button', 'view_students_button')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_per_page = 50

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(show_in_hallticket=True)

    def save_model(self, request, obj, form, change):
        obj.show_in_hallticket = True
        super().save_model(request, obj, form, change)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:exam_id>/upload/',
                self.admin_site.admin_view(self.bulk_upload_halltickets),
                name='portal_hallticket_bulk_upload',
            ),
        ]
        return custom_urls + urls

    def upload_halltickets_button(self, obj):
        url = reverse('admin:portal_hallticket_bulk_upload', args=[obj.pk])
        return format_html('<a class="button" href="{}">Upload halltickets</a>', url)
    upload_halltickets_button.short_description = 'Halltickets'

    def view_students_button(self, obj):
        url = reverse('admin:portal_student_changelist') + f'?exam__id__exact={obj.id}'
        return format_html('<a class="button" href="{}">View students</a>', url)
    view_students_button.short_description = 'Students'

    def bulk_upload_halltickets(self, request, exam_id):
        """
        Bulk upload hallticket data for ONE exam.
        Accepts CSV header 'medium' (and also legacy 'mediam').
        """
        exam = get_object_or_404(Exam, pk=exam_id)

        if request.method == "POST":
            csv_file = request.FILES["file"]
            decoded_file = csv_file.read().decode("utf-8").splitlines()
            reader = csv.DictReader(decoded_file)

            for row in reader:
                roll_number = row.get("roll_number")
                student_name = row.get("student_name")
                batch = row.get("exam_name")
                medium_val = row.get("medium") or row.get("mediam")
                exam_address = row.get("exam_address")
                mobile_number = row.get("mobile_number") or row.get("mobile_nu")
                stud_address = row.get("stud_address")

                if roll_number:
                    student, created = Student.objects.get_or_create(
                        roll_number=roll_number,
                        exam=exam,
                    )
                    if student_name:
                        student.student_name = student_name
                    if batch:
                        student.batch = batch
                    if medium_val:
                        student.medium = medium_val
                    if exam_address:
                        student.exam_address = exam_address
                    if mobile_number:
                        student.mobile_number = str(mobile_number)
                    if stud_address:
                        student.stud_address = stud_address
                    student.save()

            return redirect('admin:portal_hallticketexam_changelist')

        return render(request, 'portal/bulk_upload_halltickets.html', {
            'exam': exam,
        })


# -------------------- Result Exams Admin -------------------- #

class ResultExamAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'upload_results_button', 'view_students_button')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_per_page = 50

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(show_in_result=True)

    def save_model(self, request, obj, form, change):
        obj.show_in_result = True
        super().save_model(request, obj, form, change)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:exam_id>/upload/',
                self.admin_site.admin_view(self.bulk_upload_results),
                name='portal_result_bulk_upload',
            ),
        ]
        return custom_urls + urls

    def upload_results_button(self, obj):
        url = reverse('admin:portal_result_bulk_upload', args=[obj.pk])
        return format_html('<a class="button" href="{}">Upload results</a>', url)
    upload_results_button.short_description = 'Results'

    def view_students_button(self, obj):
        url = reverse('admin:portal_student_changelist') + f'?exam__id__exact={obj.id}'
        return format_html('<a class="button" href="{}">View students</a>', url)
    view_students_button.short_description = 'Students'

    def bulk_upload_results(self, request, exam_id):
        """
        Bulk upload results data for ONE exam.
        Accepts 'medium' (and legacy 'mediam') if present.
        """
        exam = get_object_or_404(Exam, pk=exam_id)

        if request.method == "POST":
            csv_file = request.FILES["file"]
            decoded_file = csv_file.read().decode("utf-8").splitlines()
            reader = csv.DictReader(decoded_file)

            for row in reader:
                roll_number = row.get("roll_number")
                student_name = row.get("student_name")
                sub1 = row.get("sub1")
                sub2 = row.get("sub2")
                sub3 = row.get("sub3")
                sub4 = row.get("sub4")
                sub5 = row.get("sub5")
                sub6 = row.get("sub6")
                total = row.get("total")
                result = row.get("result")
                medium_val = row.get("medium") or row.get("mediam")

                if roll_number:
                    student, created = Student.objects.get_or_create(
                        roll_number=roll_number,
                        exam=exam,
                    )
                    if student_name:
                        student.student_name = student_name

                    if sub1:
                        student.sub1 = int(sub1)
                    if sub2:
                        student.sub2 = int(sub2)
                    if sub3:
                        student.sub3 = int(sub3)
                    if sub4:
                        student.sub4 = int(sub4)
                    if sub5:
                        student.sub5 = int(sub5)
                    if sub6:
                        student.sub6 = int(sub6)

                    if total:
                        student.total = int(total)
                    if result:
                        student.result = result
                    if medium_val:
                        student.medium = medium_val

                    student.save()

            return redirect('admin:portal_resultexam_changelist')

        return render(request, 'portal/bulk_upload_results.html', {
            'exam': exam,
        })


# -------------------- Register models -------------------- #

admin.site.register(HallTicketExam, HallTicketExamAdmin)
admin.site.register(ResultExam, ResultExamAdmin)
admin.site.register(Student, StudentAdmin)
