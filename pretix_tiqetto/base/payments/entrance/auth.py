"""Authentication utilities."""

from typing import Any

from django.contrib.auth import get_user_model


def is_valid_entrance_customer(customer: Any, event: Any) -> bool:
    """Check that the customer is an active, verified account for this organizer."""
    return bool(
        customer
        and customer.organizer_id == event.organizer_id
        and customer.is_active
        and customer.is_verified
        and customer.email
    )


def get_customer_operator(customer: Any, event: Any) -> Any | None:
    """Match the verified account email and check fresh event team permissions."""
    # Only a valid signed-in customer account may be mapped to an event operator.
    if not is_valid_entrance_customer(customer, event):
        return None

    # Find one active backend account regardless of its authentication backend.
    user_model: Any = get_user_model()

    try:
        operator: Any = user_model.objects.get(
            is_active=True,
            email=customer.email,
        )
    except user_model.DoesNotExist:
        return None

    # Check event Teams; matching email or a global is_staff flag is not enough.
    if not operator.has_event_permission(event.organizer, event, "event.orders:write"):
        return None

    return operator


def get_entrance_operator(request: Any, event: Any) -> Any | None:
    """Resolve the logged-in customer to an existing event team member."""
    return get_customer_operator(getattr(request, "customer", None), event)
