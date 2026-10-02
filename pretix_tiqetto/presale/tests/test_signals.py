"""Test signals module."""

from unittest import TestCase

from pretix_tiqetto.presale.signals import (
    FONTS,
    register_html_head,
    register_plugin_fonts,
)


class TestPresaleSignals(TestCase):
    """Test presale asset registration signals."""

    def test_register_plugin_fonts(self):
        """Return the font definitions."""
        fonts = register_plugin_fonts(sender=object())

        self.assertEqual(fonts, FONTS)
        self.assertTrue(fonts["Satoshi"]["regular"]["woff2"].startswith("https://"))
        self.assertTrue(fonts["Satoshi"]["bold"]["woff2"].startswith("https://"))

    def test_register_html_head(self):
        """Include the plugin stylesheet and script in the head."""
        html = register_html_head(sender=object())

        self.assertIn("pretix_tiqetto/css/presale.css", html)
        self.assertIn("pretix_tiqetto/js/presale.js", html)
