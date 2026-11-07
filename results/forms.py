from django import forms
from django.forms import modelformset_factory

from .models import Result


class ResultScoreForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = ["ca_score", "test_score", "exam_score", "teacher_remark"]
        widgets = {
            "ca_score": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.5", "min": 0, "max": 20}),
            "test_score": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.5", "min": 0, "max": 20}),
            "exam_score": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.5", "min": 0, "max": 60}),
            "teacher_remark": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
        }


ResultScoreFormSet = modelformset_factory(Result, form=ResultScoreForm, extra=0)
