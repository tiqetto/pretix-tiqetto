"""Django URL configuration."""

from django.urls import path

from pretix_tiqetto.control.auth import views

app_name = "auth"
urlpatterns = [
    path(
        "callback/",
        views.SSOCallbackView.as_view(),
        name="callback",
    ),
]
