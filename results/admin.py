from django.contrib import admin

from .models import ClassAverage, Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = (
        "student", "subject", "school_class", "term", "total_score", "grade", "position", "status",
    )
    list_filter = ("session", "term", "school_class", "subject", "status")
    search_fields = ("student__admission_number",)
    actions = ["approve_and_recompute"]

    @admin.action(description="Approve selected results and recompute positions/averages")
    def approve_and_recompute(self, request, queryset):
        submitted = queryset.filter(status=Result.ResultStatus.SUBMITTED)
        count = submitted.count()
        affected_users = [r.student.user for r in submitted.select_related("student__user")]
        submitted.update(status=Result.ResultStatus.APPROVED)

        # Recompute positions/averages for every distinct (class, subject, session, term)
        # combo touched by this selection, then the whole-class average per (class, session, term).
        combos = queryset.values_list(
            "school_class", "subject", "session", "term"
        ).distinct()
        class_term_combos = set()
        for class_id, subject_id, session_id, term_id in combos:
            from academics.models import AcademicSession, SchoolClass, Subject, Term
            school_class = SchoolClass.objects.get(pk=class_id)
            subject = Subject.objects.get(pk=subject_id)
            session = AcademicSession.objects.get(pk=session_id)
            term = Term.objects.get(pk=term_id)
            Result.recompute_positions(school_class, subject, session, term)
            class_term_combos.add((class_id, session_id, term_id))

        for class_id, session_id, term_id in class_term_combos:
            from academics.models import AcademicSession, SchoolClass, Term
            ClassAverage.recompute_for_class(
                SchoolClass.objects.get(pk=class_id),
                AcademicSession.objects.get(pk=session_id),
                Term.objects.get(pk=term_id),
            )

        self.message_user(request, f"Approved {count} result(s) and recalculated positions/averages.")

        from notifications.utils import notify_many
        notify_many(
            affected_users,
            title="Results approved",
            message="New approved results are available on your academic history page.",
            link="/students/academic-history/",
        )


@admin.register(ClassAverage)
class ClassAverageAdmin(admin.ModelAdmin):
    list_display = ("student", "session", "term", "average_score", "overall_position")
    list_filter = ("session", "term")
