from django import forms

from .models import ProjectComment


class ProjectCommentForm(forms.ModelForm):
    # Kept invisible for people. Bots that fill it are silently discarded.
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ProjectComment
        fields = ("body",)
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 5,
                    "maxlength": 1000,
                    "placeholder": "Share a respectful comment about this project...",
                }
            ),
        }

    def clean_body(self):
        body = " ".join(self.cleaned_data["body"].split())
        if len(body) < 3:
            raise forms.ValidationError("Please write at least 3 characters.")
        return body
