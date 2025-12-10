from django.db import models


class Exam(models.Model):
    name = models.CharField(max_length=100, unique=True)
    show_in_hallticket = models.BooleanField(default=True)
    show_in_result = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name


class HallTicketExam(Exam):
    class Meta:
        proxy = True
        verbose_name = "Hallticket"
        verbose_name_plural = "Halltickets"


class ResultExam(Exam):
    class Meta:
        proxy = True
        verbose_name = "Result"
        verbose_name_plural = "Results"


class Student(models.Model):
    """
    One row per (roll_number, exam).
    """
    roll_number = models.CharField(max_length=20)
    student_name = models.CharField(max_length=100)

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name="students",
        null=True,
        blank=True,
    )

    batch = models.CharField(max_length=100, blank=True)

    sub1 = models.IntegerField(null=True, blank=True)
    sub2 = models.IntegerField(null=True, blank=True)
    sub3 = models.IntegerField(null=True, blank=True)
    sub4 = models.IntegerField(null=True, blank=True)
    sub5 = models.IntegerField(null=True, blank=True)
    sub6 = models.IntegerField(null=True, blank=True)

    total = models.IntegerField(null=True, blank=True)
    result = models.CharField(max_length=50, blank=True)

    # DB column stays "mediam", Python name is "medium"
    medium = models.CharField(
        "Medium",
        max_length=50,
        blank=True,
        db_column="mediam",
    )

    exam_address = models.CharField(max_length=50, blank=True)
    mobile_number = models.CharField(max_length=50, blank=True)
    stud_address = models.CharField(max_length=50, blank=True)

    class Meta:
        unique_together = ("roll_number", "exam")

    def __str__(self) -> str:
        return f"{self.student_name} ({self.roll_number}) - {self.exam}"
