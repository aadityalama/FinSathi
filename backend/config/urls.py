"""Root URL configuration for the FinSathi backend."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Every API route is versioned: /api/v1/... keeps future clients stable.
    path("api/v1/", include("accounts.urls")),
]
