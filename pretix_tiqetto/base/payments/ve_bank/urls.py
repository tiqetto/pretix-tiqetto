"""Django URL configuration."""

from django.urls import path

from pretix_tiqetto.base.payments.ve_bank.views import UpsertPaymentEvidence

app_name = "ve_bank"
urlpatterns = [
    path(
        "<str:order>/<str:secret>/<int:payment>/evidence/",
        UpsertPaymentEvidence.as_view(),
        name="upsert_payment_evidence",
    ),
]
