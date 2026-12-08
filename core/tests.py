from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from urllib.parse import parse_qs, urlparse

from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_static.models import StaticDevice

from .forms import DirectCloudinaryProjectForm
from .models import Credentials, Project, ProjectComment, ProjectImage, validate_project_video


class PortfolioPageTests(TestCase):
    def test_public_pages_and_discovery_files_are_available(self):
        for name in ("home", "projects", "about", "profile", "credentials", "robots", "sitemap"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200, name)

    def test_admin_video_uploader_script_is_available_without_static_cache(self):
        response = self.client.get("/admin/direct-video-uploader.js")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/javascript; charset=utf-8")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("initialiseDirectVideoUpload", response.content.decode())

    def test_projects_page_renders_saved_project_safely(self):
        project = Project.objects.create(
            title="Example project",
            description="A concise project summary.",
            link="https://example.com/project",
        )
        response = self.client.get(reverse("projects"))
        self.assertContains(response, project.title)
        self.assertContains(response, reverse("project_detail", args=[project.pk]))

        detail_response = self.client.get(reverse("project_detail", args=[project.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertNotContains(detail_response, project.link)

    def test_projects_can_be_filtered_by_collection(self):
        development_project = Project.objects.create(
            title="Development case study",
            description="A development project.",
            link="https://example.com/development",
            category=Project.Category.DEVELOPMENT,
        )
        video_project = Project.objects.create(
            title="Video edit reel",
            description="A video editing project.",
            link="https://example.com/video",
            category=Project.Category.VIDEO_EDITING,
        )

        response = self.client.get(f"{reverse('projects')}?category=video-editing")

        self.assertContains(response, video_project.title)
        self.assertNotContains(response, development_project.title)
        self.assertContains(response, 'aria-current="page"')

    def test_video_projects_render_a_video_case_study_layout(self):
        project = Project.objects.create(
            title="Video reel",
            description="A video editing project.",
            link="https://example.com/reel",
            category=Project.Category.VIDEO_EDITING,
            file="projects/reel.mp4",
        )

        response = self.client.get(reverse("project_detail", args=[project.pk]))

        self.assertContains(response, "project-video-layout")
        self.assertContains(response, project.file.url)

    def test_saved_video_uses_video_layout_even_if_category_was_not_changed(self):
        project = Project.objects.create(
            title="Uncategorised video reel",
            description="A video attached while creating the project.",
            category=Project.Category.DEVELOPMENT,
            file="portfolio/video/example-reel",
        )

        response = self.client.get(reverse("project_detail", args=[project.pk]))

        self.assertContains(response, "project-video-layout")
        self.assertNotContains(response, "Gallery coming soon.")

    def test_video_project_without_an_attached_file_shows_uploading_state(self):
        project = Project.objects.create(
            title="Uploading reel",
            description="A video project awaiting its direct Cloudinary upload.",
            category=Project.Category.VIDEO_EDITING,
        )

        response = self.client.get(reverse("project_detail", args=[project.pk]))

        self.assertContains(response, "project-video-layout")
        self.assertContains(response, "Video upload in progress")
        self.assertNotContains(response, "Gallery coming soon.")

    def test_guests_can_submit_moderated_project_comments(self):
        project = Project.objects.create(
            title="Commentable project",
            description="A project ready for discussion.",
            link="https://example.com/commentable",
        )
        detail_url = reverse("project_detail", args=[project.pk])

        response = self.client.post(detail_url, {"body": "Great work on this project.", "website": ""}, follow=True)
        comment = ProjectComment.objects.get(project=project)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(comment.guest_name.startswith("guest_"))
        self.assertFalse(comment.is_approved)
        self.assertContains(response, "waiting for approval")
        self.assertNotContains(response, comment.body)

        comment.is_approved = True
        comment.save(update_fields=["is_approved"])
        self.assertContains(self.client.get(detail_url), comment.body)

    def test_security_headers_are_present(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")


class AdminSecurityTests(TestCase):
    def test_admin_login_redirects_to_the_two_factor_flow(self):
        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 302)
        admin_login = urlparse(response["Location"])
        self.assertEqual(admin_login.path, reverse("admin:login"))

        login_response = self.client.get(response["Location"])
        self.assertEqual(login_response.status_code, 302)
        two_factor_login = urlparse(login_response["Location"])
        self.assertEqual(two_factor_login.path, reverse("two_factor:login"))
        self.assertEqual(parse_qs(two_factor_login.query)["next"], [reverse("admin:index")])

    def test_orm_treats_injection_syntax_as_data(self):
        Project.objects.create(
            title="Safe project",
            description="A normal record.",
            link="https://example.com/safe",
        )

        # QuerySet values are bound by Django's database layer; this text must
        # never turn into SQL syntax or match the record above.
        self.assertFalse(Project.objects.filter(title="' OR 1=1 --").exists())


class UploadValidationTests(TestCase):
    def test_direct_video_picker_is_visible_to_django_admin(self):
        field = DirectCloudinaryProjectForm()["file"]

        # The Cloudinary public ID is hidden, but the admin row itself must be
        # visible or Django Admin hides the picker along with the hidden input.
        self.assertFalse(field.is_hidden)
        self.assertIn('data-direct-video-file', field.as_widget())
        self.assertNotIn('data-direct-video-progress', field.as_widget())
        self.assertIn("project is published first", field.as_widget())

    def test_video_editing_project_can_be_saved_before_its_video_finishes_uploading(self):
        form = DirectCloudinaryProjectForm(
            data={
                "title": "Video edit without a file",
                "description": "This should not silently save without its video.",
                "category": Project.Category.VIDEO_EDITING,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_completed_cloudinary_video_id_is_saved_without_javascript(self):
        form = DirectCloudinaryProjectForm(
            data={
                "title": "Recovered video",
                "description": "A completed Cloudinary upload can be attached manually.",
                "category": Project.Category.VIDEO_EDITING,
                "cloudinary_video_id": "portfolio/video/recovered-reel",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        project = form.save()
        self.assertEqual(project.file.name, "portfolio/video/recovered-reel")

    def test_project_rejects_an_unapproved_file_extension(self):
        project = Project(
            title="Unsafe upload",
            description="This must not be accepted.",
            link="https://example.com",
            file=SimpleUploadedFile("payload.exe", b"not a video"),
        )
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_project_video_limit_is_250_mb(self):
        class OversizedVideo:
            name = "reel.mp4"
            size = 250 * 1024 * 1024 + 1

        with self.assertRaises(ValidationError):
            validate_project_video(OversizedVideo())

    @override_settings(CLOUDINARY_URL="cloudinary://key:secret@demo")
    def test_cloudinary_video_delivery_uses_a_browser_compatible_mp4(self):
        project = Project(file="portfolio/video/compatible-reel")

        self.assertIn("/video/upload/ac_aac,q_auto:good,vc_h264/", project.file.url)
        self.assertTrue(project.file.url.endswith("/portfolio/video/compatible-reel.mp4"))

    def test_video_project_can_optionally_include_gallery_images(self):
        video_project = Project.objects.create(
            title="Video reel",
            description="A video editing project.",
            category=Project.Category.VIDEO_EDITING,
        )
        image = ProjectImage.objects.create(
            project=video_project,
            image="projects/gallery/video-screen.png",
            description="A screen.",
        )
        self.assertEqual(video_project.images.get(), image)

    def test_credential_rejects_an_unapproved_image_extension(self):
        credential = Credentials(
            title="Unsafe image",
            description="This must not be accepted.",
            link="https://example.com",
            image=SimpleUploadedFile("payload.svg", b"<svg></svg>", content_type="image/svg+xml"),
        )
        with self.assertRaises(ValidationError):
            credential.full_clean()


class AdminVideoUploadWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="video-admin", email="video-admin@example.com", password="test-password-123"
        )
        device = StaticDevice.objects.create(user=self.user, name="test-device")
        self.client.force_login(self.user)
        session = self.client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()

    def test_project_is_published_then_receives_its_cloudinary_video(self):
        create_response = self.client.post(
            reverse("admin_project_create_draft"),
            {
                "title": "Background upload video",
                "description": "Published first, then linked to a completed Cloudinary upload.",
                "category": Project.Category.VIDEO_EDITING,
                "file": "",
            },
        )

        self.assertEqual(create_response.status_code, 201, create_response.content)
        payload = create_response.json()
        project = Project.objects.get(pk=payload["project_id"])
        self.assertFalse(bool(project.file))

        attach_response = self.client.post(payload["attach_url"], {"public_id": "portfolio/video/example-reel"})

        self.assertEqual(attach_response.status_code, 200, attach_response.content)
        project.refresh_from_db()
        self.assertEqual(project.file.name, "portfolio/video/example-reel")
        self.assertContains(self.client.get(payload["work_url"]), "project-video-layout")
