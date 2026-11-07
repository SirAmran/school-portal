from django import forms

from accounts.models import Student, User


class StudentContactForm(forms.ModelForm):
    """
    Students may only update their own contact details and photo -
    never admission number, class, session, parents, or status.
    Those stay Super-Admin-only (Phase 3 of the Super Admin module).
    """

    class Meta:
        model = User
        fields = ["phone_number", "profile_photo"]
        widgets = {
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "profile_photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class StudentAddressForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["address"]
        widgets = {
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
