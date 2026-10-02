"""Django models."""

from typing import Any

from django.core.validators import RegexValidator
from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from pretix_tiqetto.base.payments.constants import VENEZUELA_BANKS


class PaymentEvidence(models.Model):
    """This model represents payment evidence."""

    REFERENCE_REGEX = r"^\d+$"

    payment = models.OneToOneField(
        "pretixbase.OrderPayment",
        related_name="payment_evidence",
        on_delete=models.CASCADE,
        verbose_name=_("Payment"),
    )
    reference = models.CharField(
        _("Payment reference"),
        max_length=20,
        validators=[
            RegexValidator(
                REFERENCE_REGEX,
                _("Enter a numeric payment reference."),
            ),
        ],
        help_text=_("Enter the numeric payment reference."),
    )
    sending_bank = models.CharField(
        _("Sending bank"),
        max_length=4,
        choices=VENEZUELA_BANKS,
        help_text=_("Select the bank from which the payment was sent."),
    )
    receiving_bank = models.CharField(
        _("Receiving bank"),
        max_length=4,
        choices=VENEZUELA_BANKS,
        help_text=_("Select the bank to which the payment was sent."),
    )
    payment_datetime = models.DateTimeField(
        _("Payment date and time"),
        help_text=_("Enter the date and time when the payment was made."),
    )
    submitted_at = models.DateTimeField(
        _("Submission date and time"),
        help_text=_("The date and time when this payment evidence was submitted."),
        default=now,
    )

    class Meta:
        """Metadata configuration."""

        verbose_name = _("Payment Evidence")
        verbose_name_plural = _("Payment Evidences")

    def __str__(self) -> str:
        """Return a string representation of the model."""
        return f"{self.payment} - {self.reference}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Override save method."""
        self.full_clean()

        super().save(*args, **kwargs)

    def as_order_metadata(self) -> dict[str, str]:
        """Return JSON-safe fields copied to the order for organizer review."""
        return {
            "reference": self.reference,
            "sending_bank": self.sending_bank,
            "receiving_bank": self.receiving_bank,
            "payment_datetime": self.payment_datetime.isoformat(),
            "submitted_at": self.submitted_at.isoformat(),
        }
