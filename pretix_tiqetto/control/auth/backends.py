"""Authentication backends."""

import secrets
from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpRequest
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django_stubs_ext import StrOrPromise

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.pretix import base_auth_backend as BaseAuthBackend


class SSOAuthBackend(BaseAuthBackend):
    """SSO authentication backend using OpenID Connect."""

    identifier = "sso"
    REDIRECT_URI_NAME = PluginApp.plugin_url("control:auth:callback")

    @property
    def verbose_name(self) -> StrOrPromise:
        """Return the verbose name of the authentication backend."""
        return _("Login with OpenID connect")

    @property
    def visible(self) -> bool:
        """Return whether the authentication backend should be visible in the login options."""
        return True

    def encode_url_params(self, request: HttpRequest) -> str:
        """Encode the query parameters for the authentication URL."""
        state = secrets.token_urlsafe(32)
        request.session["sso_oauth_state"] = state

        return urlencode(
            {
                "client_id": settings.PRETIX_TIQETTO_SSO_CLIENT_ID,
                "redirect_uri": request.build_absolute_uri(
                    reverse(self.REDIRECT_URI_NAME),
                ),
                "response_type": "code",
                "scope": "openid profile email roles",
                "state": state,
                "prompt": "login",
            },
        )

    def authentication_url(self, request: HttpRequest) -> str:
        """Generate the authentication URL for the SSO OAuth flow."""
        return (
            f"{settings.PRETIX_TIQETTO_SSO_AUTH_URL}?{self.encode_url_params(request)}"
        )

    def request_authenticate(self, request: HttpRequest) -> None:
        """Handle the authentication request.

        We handle authentication via the OAuth redirect and callback view,
        so this default form-handling method is left empty.

        """
        return
