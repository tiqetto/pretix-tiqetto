"""Django signals."""

from typing import Any

from django.dispatch import receiver
from django.templatetags.static import static

from pretix_tiqetto.apps import PluginApp
from pretix_tiqetto.pretix import global_html_head, register_fonts

FONTS = {
    "Satoshi": {
        "regular": {
            "woff2": "https://cdn.fontshare.com/wf/TTX2Z3BF3P6Y5BQT3IV2VNOK6FL22KUT/7QYRJOI3JIMYHGY6CH7SOIFRQLZOLNJ6/KFIAZD4RUMEZIYV6FQ3T3GP5PDBDB6JY.woff2",
        },
        "bold": {
            "woff2": "https://cdn.fontshare.com/wf/LAFFD4SDUCDVQEXFPDC7C53EQ4ZELWQI/PXCT3G6LO6ICM5I3NTYENYPWJAECAWDD/GHM6WVH6MILNYOOCXHXB5GTSGNTMGXZR.woff2",
        },
    },
}


@receiver(
    register_fonts,
    dispatch_uid=PluginApp.dispatch_uid("fonts"),
)
def register_plugin_fonts(
    sender: Any, **kwargs: Any
) -> dict[str, dict[str, dict[str, str]]]:
    """Register plugins fonts."""

    return FONTS


@receiver(
    global_html_head,
    dispatch_uid=PluginApp.dispatch_uid("global_html_head"),
)
def register_html_head(sender: Any, **kwargs: Any) -> str:
    """Add HTML to the presale page head."""

    return (
        f'<link rel="stylesheet" href="{static(f"{PluginApp.name}/css/presale.css")}">'
        f'<script src="{static(f"{PluginApp.name}/js/presale.js")}"></script>'
    )
