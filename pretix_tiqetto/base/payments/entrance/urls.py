"""Django URL configuration."""

from django.urls import path

from pretix_tiqetto.base.payments.entrance.views import EntrancePaymentEvidence

app_name = "entrance"
urlpatterns = [
    path(
        "<str:order>/<str:secret>/<int:payment>/confirm/",
        EntrancePaymentEvidence.as_view(),
        name="confirm_payment",
    ),
]
