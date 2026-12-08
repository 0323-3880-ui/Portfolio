from django import forms
from django.utils.html import format_html

from .models import Project, ProjectComment


class DirectCloudinaryVideoWidget(forms.Widget):
    """An admin-visible control which keeps only the Cloudinary ID hidden."""

    def value_from_datadict(self, data, files, name):
        # JavaScript writes Cloudinary's public ID to the hidden input.
        return data.get(name)

    def id_for_label(self, id_):
        # Make Django Admin's label open the real, visible file picker.
        return f"{id_}-picker" if id_ else None

    def render(self, name, value, attrs=None, renderer=None):
        hidden_input = forms.HiddenInput().render(name, value, attrs, renderer)
        input_id = (attrs or {}).get("id", f"id_{name}")
        picker_id = f"{input_id}-picker"
        return format_html(
            '{}<div class="direct-video-upload" data-direct-video-upload>'
            '<label for="{}"><strong>Video file (optional)</strong></label>'
            '<input id="{}" type="file" accept="video/mp4,video/webm,.mp4,.webm" data-direct-video-file>'
            '<p class="help" data-direct-video-status>Select an MP4 or WebM video (maximum 250 MB). '
            'The project is published first; the video attaches after its Cloudinary upload completes.</p>'
            '<button type="button" class="button" data-direct-video-remove hidden>Remove selected video</button>'
            '</div>',
            hidden_input,
            picker_id,
            picker_id,
        )


class CloudinaryVideoReferenceField(forms.CharField):
    """Accept a Cloudinary public ID produced by the direct-upload admin UI."""

    default_error_messages = {
        "invalid_reference": "Upload the video using the Cloudinary upload control.",
    }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("required", False)
        kwargs.setdefault("label", "Video file (optional)")
        kwargs.setdefault("widget", DirectCloudinaryVideoWidget)
        super().__init__(*args, **kwargs)

    def validate(self, value):
        super().validate(value)
        if value and not value.startswith("portfolio/video/"):
            raise forms.ValidationError(self.error_messages["invalid_reference"], code="invalid_reference")


class DirectCloudinaryProjectForm(forms.ModelForm):
    # The browser uploads the bytes directly to Cloudinary. Django receives only
    # the resulting public ID, keeping Vercel's request body out of the path.
    file = CloudinaryVideoReferenceField()
    cloudinary_video_id = forms.CharField(
        required=False,
        label="Cloudinary video ID (fallback)",
        help_text=(
            "Only use this to attach a video that already completed uploading to Cloudinary. "
            "Paste its full Public ID, beginning with portfolio/video/."
        ),
        widget=forms.TextInput(
            attrs={
                "placeholder": "portfolio/video/your-video",
                "autocomplete": "off",
            }
        ),
    )

    class Meta:
        model = Project
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.file:
            self.fields["cloudinary_video_id"].initial = self.instance.file.name

    def clean(self):
        cleaned_data = super().clean()
        public_id = (cleaned_data.get("cloudinary_video_id") or "").strip()
        if public_id:
            if not public_id.startswith("portfolio/video/"):
                self.add_error(
                    "cloudinary_video_id",
                    "Paste the full Cloudinary Public ID beginning with portfolio/video/.",
                )
            else:
                # This is a normal ModelForm field, rather than a value that
                # relies on JavaScript copying text into a hidden input.
                cleaned_data["file"] = public_id
        return cleaned_data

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
