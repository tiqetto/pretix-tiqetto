"""Django URL configuration."""

from django.urls import include, path

from pretix_tiqetto.apps import PluginApp as plugin_config

event_patterns = [
    path("base/", include("pretix_tiqetto.base.event_urls")),
]

urlpatterns = [
    path(f"{plugin_config.name}/base/", include("pretix_tiqetto.base.urls")),
    path(f"{plugin_config.name}/control/", include("pretix_tiqetto.control.urls")),
]
