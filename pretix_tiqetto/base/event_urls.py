"""Event-scoped URLs."""

from django.urls import include, path

app_name = "event_base"
urlpatterns = [
    path("payments/", include("pretix_tiqetto.base.payments.urls")),
]
