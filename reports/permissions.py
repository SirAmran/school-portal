from accounts.models import User


def get_authorized_student(request, student_id):
    """
    Returns (student, error_message). Every report/transcript view goes
    through this instead of a bare Student.objects.get(), so the same
    ownership rules from the Student/Parent portals apply here too:

    - STUDENT: only their own record
    - PARENT: only a student in their own children
    - TEACHER: only a student currently in one of the classes they teach
    - SUPER_ADMIN: any student
    """
    from accounts.models import Student

    user = request.user

    if user.role == User.Role.SUPER_ADMIN:
        student = Student.objects.filter(pk=student_id).select_related("user", "current_class", "current_session").first()
        return (student, None) if student else (None, "That student record doesn't exist.")

    if user.role == User.Role.STUDENT:
        own = getattr(user, "student_profile", None)
        if own and own.pk == int(student_id):
            return own, None
        return None, "You can only access your own records."

    if user.role == User.Role.PARENT:
        parent = getattr(user, "parent_profile", None)
        if parent is None:
            return None, "No parent profile is linked to this account."
        student = parent.children.filter(pk=student_id).select_related("user", "current_class", "current_session").first()
        if student:
            return student, None
        return None, "That student isn't linked to your parent account."

    if user.role == User.Role.TEACHER:
        from academics.models import SubjectAssignment

        teacher = getattr(user, "teacher_profile", None)
        if teacher is None:
            return None, "No teacher profile is linked to this account."
        student = Student.objects.filter(pk=student_id).select_related("user", "current_class", "current_session").first()
        if student is None:
            return None, "That student record doesn't exist."
        teaches_this_class = SubjectAssignment.objects.filter(
            teacher=teacher, school_class=student.current_class
        ).exists()
        if teaches_this_class:
            return student, None
        return None, "You are not assigned to teach this student's class."

    return None, "Your account role doesn't have access to student reports."
