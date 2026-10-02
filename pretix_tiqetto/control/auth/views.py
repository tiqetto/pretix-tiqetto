"""Django views."""

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views import View

from pretix_tiqetto.control.auth.backends import SSOAuthBackend
from pretix_tiqetto.pretix import email_address_taken_error as EmailAddressTakenError
from pretix_tiqetto.pretix import process_login

User = get_user_model()


class SSOCallbackView(View):
    """View to handle the SSO provider OAuth callback."""

    BACKEND = SSOAuthBackend
    ADMIN_ROLE = getattr(settings, "PRETIX_TIQETTO_SSO_STAFF_ROLE", "pretix_staff")

    @staticmethod
    def redirect_to_login() -> HttpResponseRedirect:
        """Redirect the user to the login page."""
        return redirect("control:auth.login")

    @staticmethod
    def is_state_valid(request: HttpRequest) -> bool:
        """Validate OAuth state parameter."""
        request_state = request.GET.get("state", "")
        session_state = request.session.get("sso_oauth_state", "")

        return request_state == session_state

    def fetch_access_token(self, request: HttpRequest) -> dict:
        """Request an access token from the SSO provider."""
        response = requests.post(
            settings.PRETIX_TIQETTO_SSO_TOKEN_URL,
            auth=(
                settings.PRETIX_TIQETTO_SSO_CLIENT_ID,
                settings.PRETIX_TIQETTO_SSO_CLIENT_SECRET,
            ),
            data={
                "grant_type": "authorization_code",
                "code": request.GET.get("code", ""),
                "redirect_uri": request.build_absolute_uri(
                    reverse(self.BACKEND.REDIRECT_URI_NAME)
                ),
            },
        )
        response.raise_for_status()

        return response.json()

    @staticmethod
    def fetch_user_info(access_token: str) -> dict:
        """Fetch user info from the SSO provider."""
        response = requests.get(
            settings.PRETIX_TIQETTO_SSO_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()

        return response.json()

    def get(
        self,
        request: HttpRequest,
        *args: tuple,
        **kwargs: dict,
    ) -> HttpResponseRedirect:
        """Handle the GET request for the SSO provider OAuth callback."""

        # Verify state (CSRF protection).
        if not self.is_state_valid(request):
            messages.error(
                request,
                _("Invalid authentication state. Please try again."),
            )
            return self.redirect_to_login()

        # Fetch access token.
        try:
            access_token = self.fetch_access_token(request).get("access_token", "")
        except requests.HTTPError:
            messages.error(
                request, _("Failed to obtain access token from the SSO provider.")
            )
            return self.redirect_to_login()

        # Fetch user info from the SSO provider.
        try:
            user_data = self.fetch_user_info(access_token)
        except requests.HTTPError:
            messages.error(
                request, _("Failed to fetch user info from the SSO provider.")
            )
            return self.redirect_to_login()
        except requests.JSONDecodeError:
            messages.error(
                request, _("Failed to parse user info from the SSO provider.")
            )
            return self.redirect_to_login()

        # Ensure that the required user data is present.
        email = user_data.get("email", "")
        sub = user_data.get("sub", "")
        roles = user_data.get("roles", [])

        if not email or not sub or not roles:
            messages.error(
                request,
                _(
                    "The SSO provider did not provide required user data (email, sub, or roles)."
                ),
            )
            return self.redirect_to_login()

        # Check SSO provider roles before creating the user.
        if self.ADMIN_ROLE not in roles:
            messages.error(
                request,
                _("You do not have control panel access. Contact an administrator."),
            )
            return self.redirect_to_login()

        # Get or create the admin user mapped to the SSO provider ID.
        try:
            user = User.objects.get_or_create_for_backend(  # type: ignore[attr-defined] # pyright: ignore[reportAttributeAccessIssue]
                backend=self.BACKEND.identifier,
                identifier=sub,
                email=email,
                set_on_creation={},
                set_always={
                    "fullname": user_data.get("name", ""),
                    "locale": user_data.get("locale", settings.LANGUAGE_CODE),
                    "is_staff": self.ADMIN_ROLE in roles,
                },
            )
        except (ValueError, IntegrityError) as exception:
            messages.error(
                request,
                _("Failed to create or get user: %s") % str(exception),
            )
            return self.redirect_to_login()
        except EmailAddressTakenError:
            messages.error(
                request,
                _("Failed to create or get user: email address already taken."),
            )
            return self.redirect_to_login()

        # Process the login natively.
        return process_login(request, user, True)
