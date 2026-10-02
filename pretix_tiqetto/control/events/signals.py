"""Django signals."""

from typing import Any

from django.db.models.signals import post_save
from django.dispatch import receiver

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.pretix import event_model as Event


@receiver(
    post_save,
    sender=Event,
    dispatch_uid=PluginApp.dispatch_uid("enable_plugin"),
)
def enable_plugin(sender: Any, instance: Any, **kwargs: Any) -> None:
    """Enable the plugin in every event."""

    if PluginApp.name not in instance.get_plugins():
        instance.enable_plugin(PluginApp.name)
        instance.save(update_fields=["plugins"])
