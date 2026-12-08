import secrets
import time
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.staticfiles import finders
from django.contrib.auth.decorators import permission_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import DirectCloudinaryProjectForm, ProjectCommentForm
from .models import Credentials, Project, ProjectComment, is_cloudinary_public_id
from .storage import configure_cloudinary


COMMENT_HISTORY_SESSION_KEY = "project_comment_history"
GUEST_NAME_SESSION_KEY = "portfolio_guest_name"
COMMENT_LIMIT = 3
COMMENT_WINDOW_SECONDS = 300


@require_GET
def admin_direct_video_uploader(request):
    """Serve the admin uploader without stale static-file or auth redirects.

    It has no credential or upload-signing capability by itself. The separate
    signature endpoint is still admin-only, so making this file public lets an
    authenticated admin page consistently attach its Save listener.
    """
    script_path = finders.find("core/js/admin-direct-video-upload.js")
    if not script_path:
        script_path = Path(settings.BASE_DIR) / "static" / "core" / "js" / "admin-direct-video-upload.js"
    else:
        script_path = Path(script_path)
    response = HttpResponse(script_path.read_text(encoding="utf-8"), content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@require_POST
def cloudinary_video_signature(request):
    """Return a short-lived signed upload payload to authenticated admin users.

    The actual video bytes go directly from the browser to Cloudinary, never
    through the Vercel Function.
    """
    if not settings.CLOUDINARY_URL:
        return JsonResponse({"error": "Cloudinary is not configured."}, status=503)

    import cloudinary.utils

    configure_cloudinary()
    import cloudinary

    configuration = cloudinary.config()
    timestamp = int(time.time())
    params = {"folder": "portfolio/video", "timestamp": timestamp}
    signature = cloudinary.utils.api_sign_request(params, configuration.api_secret)
    return JsonResponse(
        {
            "api_key": configuration.api_key,
            "cloud_name": configuration.cloud_name,
            "folder": params["folder"],
            "signature": signature,
            "timestamp": timestamp,
        }
    )


@require_POST
@permission_required("core.add_project", raise_exception=True)
def admin_project_create_draft(request):
    """Create the project now; its video is attached after direct upload."""
    form = DirectCloudinaryProjectForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors.get_json_data()}, status=400)

    project = form.save()
    return JsonResponse(
        {
            "project_id": project.pk,
            "attach_url": reverse("admin_project_attach_video", args=(project.pk,)),
            "change_url": reverse("admin:core_project_change", args=(project.pk,)),
            "work_url": reverse("project_detail", args=(project.pk,)),
        },
        status=201,
    )


@require_POST
@permission_required("core.change_project", raise_exception=True)
def admin_project_attach_video(request, pk):
    """Attach a completed, signed Cloudinary upload to a saved project."""
    public_id = request.POST.get("public_id", "").strip()
    if not is_cloudinary_public_id(public_id):
        return JsonResponse({"error": "The uploaded video reference is invalid."}, status=400)

    project = get_object_or_404(Project, pk=pk)
    project.file = public_id
    project.save(update_fields=["file"])
    return JsonResponse({"ok": True, "work_url": reverse("project_detail", args=(project.pk,))})


def home(request):
    # Keep the homepage carousel in sync with every project uploaded in admin.
    return render(request, "core/home.html", {"featured_projects": Project.objects.all()})


def projects(request):
    selected_category = request.GET.get("category", "all")
    projects = Project.objects.prefetch_related("images")
    category_values = {value for value, _label in Project.Category.choices}

    if selected_category in category_values:
        projects = projects.filter(category=selected_category)
    else:
        selected_category = "all"

    return render(
        request,
        "core/projects.html",
        {
            "projects": projects,
            "project_categories": Project.Category.choices,
            "selected_category": selected_category,
        },
    )


def _guest_name(request):
    guest_name = request.session.get(GUEST_NAME_SESSION_KEY)
    if not guest_name:
        guest_name = f"guest_{secrets.token_hex(4)}"
        request.session[GUEST_NAME_SESSION_KEY] = guest_name
    return guest_name


def _comment_rate_limited(request):
    now = time.time()
    history = [timestamp for timestamp in request.session.get(COMMENT_HISTORY_SESSION_KEY, []) if now - timestamp < COMMENT_WINDOW_SECONDS]
    if len(history) >= COMMENT_LIMIT:
        request.session[COMMENT_HISTORY_SESSION_KEY] = history
        return True
    history.append(now)
    request.session[COMMENT_HISTORY_SESSION_KEY] = history
    return False


@require_http_methods(["GET", "POST"])
def project_detail(request, pk):
    project = get_object_or_404(Project.objects.prefetch_related("images"), pk=pk)
    form = ProjectCommentForm()

    if request.method == "POST":
        form = ProjectCommentForm(request.POST)
        if form.is_valid():
            if form.cleaned_data["website"]:
                messages.success(request, "Thanks. Your comment has been submitted for review.")
            elif _comment_rate_limited(request):
                messages.error(request, "Please wait a few minutes before posting another comment.")
            else:
                ProjectComment.objects.create(
                    project=project,
                    guest_name=_guest_name(request),
                    body=form.cleaned_data["body"],
                )
                messages.success(request, "Thanks. Your comment is waiting for approval.")
            return redirect(f"{reverse('project_detail', args=[project.pk])}#comments")

    return render(
        request,
        "core/project_detail.html",
        {
            "project": project,
            "images": project.images.all(),
            "comment_form": form,
            "comments": project.comments.filter(is_approved=True),
            # A video-editing project is published before its browser upload
            # completes. Keep its video presentation during that brief state
            # instead of showing the development gallery placeholder.
            "is_video_project": (
                project.category == Project.Category.VIDEO_EDITING or bool(project.file)
            ),
            "video_is_uploading": (
                project.category == Project.Category.VIDEO_EDITING and not bool(project.file)
            ),
        },
    )


def about(request):
    return render(request, "core/about.html")


def profile(request):
    return render(request, "core/profile.html")


def credentials(request):
    return render(request, "core/credentials.html", {"credentials": Credentials.objects.all()})


def robots_txt(request):
    content = f"User-agent: *\nAllow: /\nSitemap: {request.build_absolute_uri(reverse('sitemap'))}\n"
    return HttpResponse(content, content_type="text/plain")


def sitemap(request):
    pages = ("home", "projects", "about", "profile", "credentials")
    locations = "".join(
        f"<url><loc>{request.build_absolute_uri(reverse(page))}</loc></url>" for page in pages
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locations}</urlset>'
    return HttpResponse(xml, content_type="application/xml")
