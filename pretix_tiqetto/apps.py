"""Plugin configuration."""

from django.utils.translation import gettext_lazy as _

from pretix_tiqetto import __version__
from pretix_tiqetto.pretix import plugin_config as PluginConfig

APP_NAME = "pretix_tiqetto"


class PluginApp(PluginConfig):
    """Plugin configuration."""

    name = APP_NAME
    verbose_name = _("Tiqetto Plugin")
    default = True

    class PretixPluginMeta:
        """Plugin metadata."""

        name = _("Tiqetto Plugin")
        description = _("Tiqetto Pretix Plugin.")
        author = "Tiqetto"
        category = "OTHER"
        version = __version__
        compatibility = "pretix>=2025.7"
        visible = False

    def ready(self) -> None:
        """Initialize the plugin."""
        # Import each feature explicitly so Django registers its receivers once.
        from pretix_tiqetto.base.payments.entrance.signals import (  # noqa: F401
            register_entrance_payment_provider,
        )
        from pretix_tiqetto.base.payments.ve_bank.signals import (  # noqa: F401
            register_ve_bank_notification_types,
            register_ve_bank_payment_provider,
        )
        from pretix_tiqetto.control.events.signals import (  # noqa: F401
            enable_plugin,
        )
        from pretix_tiqetto.presale.signals import (  # noqa: F401
            register_html_head,
            register_plugin_fonts,
        )

    @staticmethod
    def dispatch_uid(name: str) -> str:
        """Build a unique dispatch UID for signals."""
        return f"{APP_NAME}_{name}"

    @staticmethod
    def plugin_url(name: str) -> str:
        """Build the plugin URL for the given name."""
        return f"plugins:{APP_NAME}:{name}"

    @staticmethod
    def template_path(path: str) -> str:
        """Build the full template path."""
        return f"{APP_NAME}/{path}"
