from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from .models import Credentials, Project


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


def project_detail(request, pk):
    project = get_object_or_404(Project.objects.prefetch_related("images"), pk=pk)
    return render(request, "core/project_detail.html", {"project": project, "images": project.images.all()})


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
