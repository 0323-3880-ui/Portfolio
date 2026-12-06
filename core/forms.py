from django import forms

from .models import Project, ProjectComment


class CloudinaryVideoReferenceField(forms.CharField):
    """Accept a Cloudinary public ID produced by the direct-upload admin UI."""

    default_error_messages = {
        "invalid_reference": "Upload the video using the Cloudinary upload control.",
    }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("widget", forms.HiddenInput)
        super().__init__(*args, **kwargs)

    def validate(self, value):
        super().validate(value)
        if value and not value.startswith("portfolio/video/"):
            raise forms.ValidationError(self.error_messages["invalid_reference"], code="invalid_reference")


class DirectCloudinaryProjectForm(forms.ModelForm):
    # The browser uploads the bytes directly to Cloudinary. Django receives only
    # the resulting public ID, keeping Vercel's request body out of the path.
    file = CloudinaryVideoReferenceField()

    class Meta:
        model = Project
        fields = "__all__"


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
