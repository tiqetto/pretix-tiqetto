"""Test signals module."""

from unittest import TestCase
from unittest.mock import Mock

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.control.events.signals import enable_plugin


class TestEnablePluginSignal(TestCase):
    """Test enable_plugin signal receiver."""

    def setUp(self):
        """Set up test fixtures."""
        self.event = Mock()

    def test_event_save_enables_plugin_if_missing(self):
        """Enable and save the plugin when it is missing from an event."""
        self.event.get_plugins.return_value = []

        enable_plugin(sender=object(), instance=self.event)

        self.event.enable_plugin.assert_called_once_with(PluginApp.name)
        self.event.save.assert_called_once_with(update_fields=["plugins"])

    def test_event_save_does_not_enable_plugin_twice(self):
        """Leave events unchanged when the plugin is already enabled."""
        self.event.get_plugins.return_value = [PluginApp.name]

        enable_plugin(sender=object(), instance=self.event)

        self.event.enable_plugin.assert_not_called()
        self.event.save.assert_not_called()
