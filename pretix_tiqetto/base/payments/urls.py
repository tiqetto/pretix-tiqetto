"""Django URL configuration."""

from django.urls import include, path

app_name = "payments"
urlpatterns = [
    path("entrance/", include("pretix_tiqetto.base.payments.entrance.urls")),
    path("ve_bank/", include("pretix_tiqetto.base.payments.ve_bank.urls")),
]
