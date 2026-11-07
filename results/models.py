from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


GRADE_SCALE = (
    (70, 100, "A", "Excellent"),
    (60, 69, "B", "Very Good"),
    (50, 59, "C", "Good"),
    (45, 49, "D", "Fair"),
    (40, 44, "E", "Pass"),
    (0, 39, "F", "Fail"),
)


def grade_and_remark_for(total):
    for low, high, grade, remark in GRADE_SCALE:
        if low <= total <= high:
            return grade, remark
    return "F", "Fail"


class Result(models.Model):
    class ResultStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"

    student = models.ForeignKey(
        "accounts.Student", on_delete=models.CASCADE, related_name="results"
    )
    subject = models.ForeignKey(
        "academics.Subject", on_delete=models.CASCADE, related_name="results"
    )
    school_class = models.ForeignKey(
        "academics.SchoolClass", on_delete=models.CASCADE, related_name="results"
    )
    session = models.ForeignKey("academics.AcademicSession", on_delete=models.CASCADE)
    term = models.ForeignKey("academics.Term", on_delete=models.CASCADE)
    teacher = models.ForeignKey(
        "accounts.Teacher", on_delete=models.SET_NULL, null=True, related_name="entered_results"
    )

    ca_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(20)]
    )
    test_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(20)]
    )
    exam_score = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(60)]
    )
    total_score = models.DecimalField(max_digits=5, decimal_places=2, editable=False, default=0)
    grade = models.CharField(max_length=2, editable=False, blank=True)
    remark = models.CharField(max_length=50, editable=False, blank=True)
    position = models.PositiveIntegerField(null=True, blank=True, editable=False)

    teacher_remark = models.CharField(max_length=255, blank=True)
    principal_remark = models.CharField(max_length=255, blank=True)

    status = models.CharField(max_length=20, choices=ResultStatus.choices, default=ResultStatus.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "subject", "session", "term")
        ordering = ["-session", "term", "subject"]

    def save(self, *args, **kwargs):
        self.total_score = (self.ca_score or 0) + (self.test_score or 0) + (self.exam_score or 0)
        self.grade, self.remark = grade_and_remark_for(self.total_score)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.term}"

    @classmethod
    def recompute_positions(cls, school_class, subject, session, term):
        """
        Ranks all students in a class for a given subject/term by total_score,
        descending, and stores each student's position (1 = highest score).
        Call this after result submissions are finalized for a subject.
        """
        qs = cls.objects.filter(
            school_class=school_class, subject=subject, session=session, term=term
        ).order_by("-total_score")
        rank = 0
        last_score = None
        for idx, result in enumerate(qs, start=1):
            if result.total_score != last_score:
                rank = idx
                last_score = result.total_score
            result.position = rank
            result.save(update_fields=["position"])


class ClassAverage(models.Model):
    """
    Aggregate average score per student per term, used to compute overall
    class position across all subjects for the report card.
    """

    student = models.ForeignKey(
        "accounts.Student", on_delete=models.CASCADE, related_name="term_averages"
    )
    session = models.ForeignKey("academics.AcademicSession", on_delete=models.CASCADE)
    term = models.ForeignKey("academics.Term", on_delete=models.CASCADE)
    average_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    overall_position = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "session", "term")

    def __str__(self):
        return f"{self.student} average for {self.term}"

    @classmethod
    def recompute_for_class(cls, school_class, session, term):
        """
        Averages each student's APPROVED subject scores for the term into
        one overall average, then ranks the whole class by that average.
        Run this after all of a class's subject results are approved for
        a term - it's what powers the "overall position" on a report card.
        """
        from accounts.models import Student

        students = Student.objects.filter(current_class=school_class)
        records = []
        for student in students:
            subject_results = Result.objects.filter(
                student=student, school_class=school_class, session=session,
                term=term, status=Result.ResultStatus.APPROVED,
            )
            if not subject_results.exists():
                continue
            total = sum(r.total_score for r in subject_results)
            average = round(total / subject_results.count(), 2)
            record, _ = cls.objects.update_or_create(
                student=student, session=session, term=term,
                defaults={"average_score": average},
            )
            records.append(record)

        records.sort(key=lambda r: r.average_score, reverse=True)
        rank = 0
        last_average = None
        for idx, record in enumerate(records, start=1):
            if record.average_score != last_average:
                rank = idx
                last_average = record.average_score
            record.overall_position = rank
            record.save(update_fields=["overall_position"])
        return records
