"""Discord Webhook client for sending ticket alerts and status updates."""

from __future__ import annotations

import html
import re
from typing import Any

import requests

_HTML_TAG_MAP = (
    (re.compile(r"</?b>", re.IGNORECASE), "**"),
    (re.compile(r"</?i>", re.IGNORECASE), "*"),
    (re.compile(r"</?code>", re.IGNORECASE), "`"),
)

# Discord message flag: SUPPRESS_NOTIFICATIONS (1 << 12)
_SUPPRESS_NOTIFICATIONS_FLAG = 4096
_DISCORD_MAX_CONTENT_LEN = 2000


def html_to_discord_markdown(text: str) -> str:
    """Convert Telegram-style HTML formatting to Discord Markdown."""
    converted = text
    for pattern, replacement in _HTML_TAG_MAP:
        converted = pattern.sub(replacement, converted)
    return html.unescape(converted)


class DiscordWebhookClient:
    """Minimal, resilient Discord Webhook client."""

    def __init__(self, webhook_url: str, username: str = "Cineplex Alert") -> None:
        self.webhook_url = webhook_url.strip()
        self.username = username
        self.session = requests.Session()

    def send_message(self, text: str, disable_notification: bool = False) -> bool:
        """Send a message to the configured Discord Webhook."""
        content = html_to_discord_markdown(text)
        if len(content) > _DISCORD_MAX_CONTENT_LEN:
            content = content[: _DISCORD_MAX_CONTENT_LEN - 3] + "..."

        payload: dict[str, Any] = {
            "content": content,
            "username": self.username,
        }
        if disable_notification:
            payload["flags"] = _SUPPRESS_NOTIFICATIONS_FLAG

        try:
            resp = self.session.post(
                self.webhook_url,
                json=payload,
                timeout=15,
            )
            return resp.status_code in (200, 204)
        except Exception:
            return False

    def get_commands(self, last_update_id: int, timeout: int = 0) -> tuple[list[Any], int]:
        """Discord Webhooks are push-only; no incoming commands."""
        return [], last_update_id
