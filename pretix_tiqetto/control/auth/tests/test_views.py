"""Test views module."""

from unittest import TestCase
from unittest.mock import Mock, patch

from pretix_tiqetto.control.auth.views import SSOCallbackView

MODULE_PATH = "pretix_tiqetto.control.auth.views"


class TestSSOCallbackView(TestCase):
    """Test SSOCallbackView methods."""

    def setUp(self):
        """Set up test fixtures."""
        self.view = SSOCallbackView()
        self.request = Mock(
            GET={"state": "valid", "code": "authorization-code"},
            session={"sso_oauth_state": "valid"},
        )

    @patch(f"{MODULE_PATH}.redirect")
    def test_redirect_to_login_calls_named_login_route(self, redirect_mock):
        """Test the login redirect route."""
        response = self.view.redirect_to_login()

        redirect_mock.assert_called_once_with("control:auth.login")
        self.assertIs(response, redirect_mock.return_value)

    def test_state_validation_compares_query_and_session_values(self):
        """Test matching and mismatching OAuth state values."""
        self.assertTrue(self.view.is_state_valid(self.request))
        self.request.GET["state"] = "wrong"
        self.assertFalse(self.view.is_state_valid(self.request))

    @patch(f"{MODULE_PATH}.reverse", return_value="/callback/")
    @patch(f"{MODULE_PATH}.requests.post")
    @patch(
        f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_TOKEN_URL",
        "https://identity.example/token",
    )
    @patch(f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_CLIENT_ID", "client-id")
    @patch(f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_CLIENT_SECRET", "client-secret")
    def test_fetch_access_token_calls_token_endpoint(self, post_mock, reverse_mock):
        """Test access-token request and response handling."""
        self.request.build_absolute_uri.return_value = "https://shop.example/callback/"
        response = Mock()
        response.json.return_value = {"access_token": "token"}
        post_mock.return_value = response

        result = self.view.fetch_access_token(self.request)

        self.assertEqual(result, {"access_token": "token"})
        post_mock.assert_called_once_with(
            "https://identity.example/token",
            auth=("client-id", "client-secret"),
            data={
                "grant_type": "authorization_code",
                "code": "authorization-code",
                "redirect_uri": "https://shop.example/callback/",
            },
        )
        response.raise_for_status.assert_called_once_with()
        response.json.assert_called_once_with()
        reverse_mock.assert_called_once_with(self.view.BACKEND.REDIRECT_URI_NAME)
        self.request.build_absolute_uri.assert_called_once_with("/callback/")

    @patch(f"{MODULE_PATH}.requests.get")
    @patch(
        f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_USERINFO_URL",
        "https://identity.example/userinfo",
    )
    def test_fetch_user_info_calls_userinfo_endpoint(self, get_mock):
        """Test user-info request and response handling."""
        response = Mock()
        response.json.return_value = {"sub": "user-id"}
        get_mock.return_value = response

        result = self.view.fetch_user_info("access-token")

        self.assertEqual(result, {"sub": "user-id"})
        get_mock.assert_called_once_with(
            "https://identity.example/userinfo",
            headers={"Authorization": "Bearer access-token"},
        )
        response.raise_for_status.assert_called_once_with()
        response.json.assert_called_once_with()

    @patch(f"{MODULE_PATH}.messages.error")
    @patch.object(SSOCallbackView, "redirect_to_login")
    def test_callback_rejects_invalid_state(self, redirect_mock, message_mock):
        """Test invalid state redirects to login and reports an error."""
        response = Mock()
        redirect_mock.return_value = response
        self.request.GET["state"] = "invalid"

        result = self.view.get(self.request)

        self.assertIs(result, response)
        message_mock.assert_called_once()
        redirect_mock.assert_called_once_with()

    @patch(f"{MODULE_PATH}.messages.error")
    @patch.object(SSOCallbackView, "redirect_to_login")
    @patch.object(
        SSOCallbackView, "fetch_user_info", return_value={"email": "staff@example.com"}
    )
    @patch.object(
        SSOCallbackView, "fetch_access_token", return_value={"access_token": "token"}
    )
    def test_callback_rejects_missing_required_identity_data(
        self, token_mock, userinfo_mock, redirect_mock, message_mock
    ):
        """Test missing identity fields redirect to login."""
        result = self.view.get(self.request)

        self.assertIs(result, redirect_mock.return_value)
        token_mock.assert_called_once_with(self.request)
        userinfo_mock.assert_called_once_with("token")
        message_mock.assert_called_once()
        redirect_mock.assert_called_once_with()

    @patch(f"{MODULE_PATH}.messages.error")
    @patch.object(SSOCallbackView, "redirect_to_login")
    @patch.object(
        SSOCallbackView,
        "fetch_user_info",
        return_value={
            "email": "staff@example.com",
            "sub": "user-id",
            "roles": ["customer"],
        },
    )
    @patch.object(
        SSOCallbackView, "fetch_access_token", return_value={"access_token": "token"}
    )
    def test_callback_rejects_user_without_staff_role(
        self, token_mock, userinfo_mock, redirect_mock, message_mock
    ):
        """Test users without the required role are rejected."""
        result = self.view.get(self.request)

        self.assertIs(result, redirect_mock.return_value)
        token_mock.assert_called_once_with(self.request)
        userinfo_mock.assert_called_once_with("token")
        message_mock.assert_called_once()
        redirect_mock.assert_called_once_with()

    @patch(f"{MODULE_PATH}.process_login", return_value="logged-in")
    @patch(f"{MODULE_PATH}.User")
    @patch.object(
        SSOCallbackView,
        "fetch_user_info",
        return_value={
            "email": "staff@example.com",
            "sub": "identity-1",
            "roles": ["pretix_staff"],
            "name": "Staff Member",
        },
    )
    @patch.object(
        SSOCallbackView, "fetch_access_token", return_value={"access_token": "token"}
    )
    def test_callback_creates_staff_user_and_processes_login(
        self, token_mock, userinfo_mock, user_model_mock, process_login_mock
    ):
        """Test a staff identity maps to a user and completes login."""
        response = self.view.get(self.request)
        user = user_model_mock.objects.get_or_create_for_backend.return_value

        self.assertEqual(response, "logged-in")
        token_mock.assert_called_once_with(self.request)
        userinfo_mock.assert_called_once_with("token")
        user_model_mock.objects.get_or_create_for_backend.assert_called_once()
        process_login_mock.assert_called_once_with(self.request, user, True)
