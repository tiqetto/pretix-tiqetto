"""Test auth module."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from pretix_tiqetto.base.payments.entrance.auth import (
    get_customer_operator,
    get_entrance_operator,
    is_valid_entrance_customer,
)

MODULE_PATH = "pretix_tiqetto.base.payments.entrance.auth"


class TestIsValidEntranceCustomer(TestCase):
    """Test is_valid_entrance_customer function."""

    def setUp(self):
        """Set up test fixtures."""
        self.event = SimpleNamespace(organizer_id=1)
        self.customer = SimpleNamespace(
            organizer_id=1,
            is_active=True,
            is_verified=True,
            email="staff@example.com",
        )

    def test_valid_customer(self):
        """Accept an active, verified customer for the event organizer."""
        self.assertTrue(is_valid_entrance_customer(self.customer, self.event))

    def test_inactive_customer(self):
        """Reject an inactive customer."""
        self.customer.is_active = False

        self.assertFalse(is_valid_entrance_customer(self.customer, self.event))

    def test_unverified_customer(self):
        """Reject an unverified customer."""
        self.customer.is_verified = False

        self.assertFalse(is_valid_entrance_customer(self.customer, self.event))

    def test_customer_from_another_organizer(self):
        """Reject a customer belonging to another organizer."""
        self.customer.organizer_id = 2

        self.assertFalse(is_valid_entrance_customer(self.customer, self.event))

    def test_missing_customer_or_email(self):
        """Reject absent customers and customers without an email."""
        self.assertFalse(is_valid_entrance_customer(None, self.event))
        self.customer.email = ""
        self.assertFalse(is_valid_entrance_customer(self.customer, self.event))


class TestGetCustomerOperator(TestCase):
    """Test get_customer_operator function."""

    def setUp(self):
        """Set up test fixtures."""
        self.event = SimpleNamespace(organizer_id=1, organizer=object())
        self.customer = SimpleNamespace(
            organizer_id=1,
            is_active=True,
            is_verified=True,
            email="staff@example.com",
        )

    @patch(f"{MODULE_PATH}.get_user_model")
    def test_returns_operator_with_event_permission(self, get_user_model_mock):
        """Return the matching active user with event order-write permission."""
        operator = Mock()
        operator.has_event_permission.return_value = True
        user_model = SimpleNamespace(
            DoesNotExist=type("DoesNotExist", (Exception,), {}),
            objects=SimpleNamespace(get=Mock(return_value=operator)),
        )
        get_user_model_mock.return_value = user_model

        result = get_customer_operator(self.customer, self.event)

        self.assertIs(result, operator)
        user_model.objects.get.assert_called_once_with(
            is_active=True,
            email=self.customer.email,
        )
        operator.has_event_permission.assert_called_once_with(
            self.event.organizer, self.event, "event.orders:write"
        )

    @patch(f"{MODULE_PATH}.get_user_model")
    def test_returns_none_when_user_is_missing(self, get_user_model_mock):
        """Return None when no active backend user matches the email."""
        does_not_exist = type("DoesNotExist", (Exception,), {})
        user_model = SimpleNamespace(
            DoesNotExist=does_not_exist,
            objects=SimpleNamespace(get=Mock(side_effect=does_not_exist)),
        )
        get_user_model_mock.return_value = user_model

        self.assertIsNone(get_customer_operator(self.customer, self.event))
        user_model.objects.get.assert_called_once_with(
            is_active=True,
            email=self.customer.email,
        )

    @patch(f"{MODULE_PATH}.get_user_model")
    def test_returns_none_without_event_permission(self, get_user_model_mock):
        """Return None when the matching user lacks event order-write permission."""
        operator = Mock()
        operator.has_event_permission.return_value = False
        user_model = SimpleNamespace(
            DoesNotExist=type("DoesNotExist", (Exception,), {}),
            objects=SimpleNamespace(get=Mock(return_value=operator)),
        )
        get_user_model_mock.return_value = user_model

        self.assertIsNone(get_customer_operator(self.customer, self.event))
        operator.has_event_permission.assert_called_once_with(
            self.event.organizer, self.event, "event.orders:write"
        )

    @patch(f"{MODULE_PATH}.get_user_model")
    def test_invalid_customer_is_rejected_before_user_lookup(self, get_user_model_mock):
        """Do not query for users when the customer account is invalid."""
        self.customer.is_verified = False

        self.assertIsNone(get_customer_operator(self.customer, self.event))

        get_user_model_mock.assert_not_called()


class TestGetEntranceOperator(TestCase):
    """Test get_entrance_operator function."""

    def setUp(self):
        """Set up test fixtures."""
        self.customer = object()
        self.event = object()
        self.request = SimpleNamespace(customer=self.customer)

    @patch(f"{MODULE_PATH}.get_customer_operator")
    def test_delegates_customer_and_event(self, get_customer_operator_mock):
        """Resolve the request customer through get_customer_operator."""
        operator = object()
        get_customer_operator_mock.return_value = operator

        result = get_entrance_operator(self.request, self.event)

        self.assertIs(result, operator)
        get_customer_operator_mock.assert_called_once_with(self.customer, self.event)

    @patch(f"{MODULE_PATH}.get_customer_operator")
    def test_missing_request_customer_delegates_none(self, get_customer_operator_mock):
        """Pass None through when the request has no customer attribute."""
        request = SimpleNamespace()

        get_entrance_operator(request, self.event)

        get_customer_operator_mock.assert_called_once_with(None, self.event)
