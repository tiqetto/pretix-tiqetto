"""Django URL configuration."""

from django.urls import include, path

app_name = "control"
urlpatterns = [
    path("auth/", include("pretix_tiqetto.control.auth.urls")),
]
