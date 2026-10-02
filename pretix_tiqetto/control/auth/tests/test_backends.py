"""Test backends module."""

from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

from pretix_tiqetto.control.auth.backends import SSOAuthBackend

MODULE_PATH = "pretix_tiqetto.control.auth.backends"


class TestSSOAuthBackend(TestCase):
    """Test SSOAuthBackend class."""

    def setUp(self):
        """Set up test fixtures."""
        self.backend = SSOAuthBackend()
        self.request = Mock()
        self.request.session = {}
        self.request.build_absolute_uri.return_value = "https://shop.example/callback/"

    @patch(f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_CLIENT_ID", "client-id")
    @patch(f"{MODULE_PATH}.reverse", return_value="/callback/")
    @patch(f"{MODULE_PATH}.secrets.token_urlsafe", return_value="fixed-state")
    def test_encode_url_params_stores_state_and_calls_url_helpers(
        self, token_urlsafe_mock, reverse_mock
    ):
        """Test OIDC query values, stored state, and URL helper calls."""
        params = parse_qs(self.backend.encode_url_params(self.request))

        self.assertEqual(params["client_id"], ["client-id"])
        self.assertEqual(params["redirect_uri"], ["https://shop.example/callback/"])
        self.assertEqual(params["response_type"], ["code"])
        self.assertEqual(params["scope"], ["openid profile email roles"])
        self.assertEqual(params["state"], ["fixed-state"])
        self.assertEqual(params["prompt"], ["login"])
        self.assertEqual(self.request.session, {"sso_oauth_state": "fixed-state"})
        token_urlsafe_mock.assert_called_once_with(32)
        reverse_mock.assert_called_once_with(self.backend.REDIRECT_URI_NAME)
        self.request.build_absolute_uri.assert_called_once_with("/callback/")

    @patch(
        f"{MODULE_PATH}.settings.PRETIX_TIQETTO_SSO_AUTH_URL",
        "https://identity.example/authorize",
    )
    @patch.object(SSOAuthBackend, "encode_url_params", return_value="state=fixed")
    def test_authentication_url_delegates_encoding_and_adds_auth_endpoint(
        self, encode_mock
    ):
        """Test authentication URL delegates query encoding."""
        url = self.backend.authentication_url(self.request)

        self.assertEqual(url, "https://identity.example/authorize?state=fixed")
        encode_mock.assert_called_once_with(self.request)

    def test_visible_is_true(self):
        """Test that the backend is available as a login option."""
        self.assertTrue(self.backend.visible)

    def test_verbose_name(self):
        """Test the backend display name."""
        self.assertEqual(str(self.backend.verbose_name), "Login with OpenID connect")

    def test_request_authenticate_is_a_noop(self):
        """Test request authentication is handled by the callback view."""
        self.assertIsNone(self.backend.request_authenticate(self.request))
