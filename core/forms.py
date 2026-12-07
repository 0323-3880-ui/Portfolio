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
            'It uploads securely to Cloudinary before you save this project.</p>'
            '<div data-direct-video-progress-wrap hidden style="align-items:center; display:flex; gap:.65rem; margin:.65rem 0;">'
            '<progress data-direct-video-progress max="100" value="0" style="height:1rem; width:16rem;"></progress>'
            '<strong data-direct-video-percent aria-live="polite">0%</strong>'
            '</div>'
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

    class Meta:
        model = Project
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        is_video_edit = cleaned_data.get("category") == Project.Category.VIDEO_EDITING
        uploaded_video = cleaned_data.get("file") or getattr(self.instance.file, "name", "")

        if is_video_edit and not uploaded_video:
            self.add_error(
                "file",
                "Upload a video and wait for the “Uploaded … Save this project” confirmation before saving.",
            )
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
