from django.db import models


class AcademicSession(models.Model):
    """e.g. 2025/2026"""

    name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return self.name


class Term(models.Model):
    class TermName(models.TextChoices):
        FIRST = "FIRST", "First Term"
        SECOND = "SECOND", "Second Term"
        THIRD = "THIRD", "Third Term"

    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name="terms")
    name = models.CharField(max_length=10, choices=TermName.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        unique_together = ("session", "name")
        ordering = ["session", "start_date"]

    def __str__(self):
        return f"{self.get_name_display()} - {self.session.name}"


class SchoolClass(models.Model):
    """e.g. JSS1, JSS2, SS3 Science"""

    name = models.CharField(max_length=50, unique=True)
    level = models.CharField(
        max_length=20,
        choices=[("JUNIOR", "Junior Secondary"), ("SENIOR", "Senior Secondary")],
    )
    class_teacher = models.ForeignKey(
        "accounts.Teacher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervised_classes",
    )
    capacity = models.PositiveIntegerField(default=40)

    class Meta:
        verbose_name_plural = "School Classes"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    classes = models.ManyToManyField(SchoolClass, related_name="subjects", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class SubjectAssignment(models.Model):
    """Which teacher teaches which subject to which class."""

    teacher = models.ForeignKey(
        "accounts.Teacher", on_delete=models.CASCADE, related_name="subject_assignments"
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_assignments")
    school_class = models.ForeignKey(
        SchoolClass, on_delete=models.CASCADE, related_name="subject_assignments"
    )
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("teacher", "subject", "school_class", "session")

    def __str__(self):
        return f"{self.teacher} teaches {self.subject} to {self.school_class}"


class Timetable(models.Model):
    class Day(models.TextChoices):
        MONDAY = "MON", "Monday"
        TUESDAY = "TUE", "Tuesday"
        WEDNESDAY = "WED", "Wednesday"
        THURSDAY = "THU", "Thursday"
        FRIDAY = "FRI", "Friday"

    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="timetable_entries")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="timetable_entries")
    teacher = models.ForeignKey("accounts.Teacher", on_delete=models.CASCADE, related_name="timetable_entries")
    day = models.CharField(max_length=3, choices=Day.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["day", "start_time"]

    def __str__(self):
        return f"{self.school_class} - {self.subject} ({self.get_day_display()} {self.start_time}-{self.end_time})"


class Attendance(models.Model):
    """
    Not in the original spec's database design list, but the Parent
    Portal explicitly asks for a "Child Attendance Summary" and "View
    Attendance" - this is the minimal table needed to support that.
    Entered via Django admin for now; a dedicated teacher marking UI can
    be added later if wanted.
    """

    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"
        EXCUSED = "EXCUSED", "Excused"

    student = models.ForeignKey("accounts.Student", on_delete=models.CASCADE, related_name="attendance_records")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="attendance_records")
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE)
    term = models.ForeignKey(Term, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    recorded_by = models.ForeignKey(
        "accounts.Teacher", on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_recorded"
    )

    class Meta:
        unique_together = ("student", "date")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.student} - {self.date} - {self.get_status_display()}"
