"""Entrypoint for the Star Cineplex Bali Arcade Hall 3 Telegram Ticket Alert Bot."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from src.bot_runner import run_session
from src.discord_client import DiscordWebhookClient
from src.state_store import load_state, save_state
from src.telegram_client import TelegramClient


class MultiNotifier:
    """Broadcasts messages to all configured clients and polls commands from Telegram if enabled."""

    def __init__(self, clients: list, command_client=None) -> None:
        self.clients = clients
        self.command_client = command_client

    def send_message(self, text: str, disable_notification: bool = False) -> bool:
        results = [c.send_message(text, disable_notification=disable_notification) for c in self.clients]
        return any(results)

    def get_commands(self, last_update_id: int, timeout: int = 0):
        if self.command_client is not None:
            return self.command_client.get_commands(last_update_id, timeout=timeout)
        return [], last_update_id


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Star Cineplex Bali Arcade Hall 3 ticket alert monitor."
    )
    parser.add_argument(
        "--session-seconds",
        type=int,
        default=240,
        help="How long this runner session stays active (0 = single check pass).",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=Path("state/state.json"),
        help="Path to persistent state JSON file.",
    )
    return parser.parse_args()


def main() -> int:
    discord_webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    clients = []
    tg_client = None

    if discord_webhook_url:
        clients.append(DiscordWebhookClient(webhook_url=discord_webhook_url))
    if token and chat_id:
        tg_client = TelegramClient(bot_token=token, chat_id=chat_id)
        clients.append(tg_client)

    if not clients:
        print(
            "ERROR: Set DISCORD_WEBHOOK_URL or both TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.",
            file=sys.stderr,
        )
        return 1

    args = parse_args()
    state = load_state(args.state_file)
    notifier = clients[0] if len(clients) == 1 else MultiNotifier(clients, command_client=tg_client)

    try:
        run_session(
            state=state,
            tg=notifier,
            session_seconds=args.session_seconds,
            save_fn=lambda s: save_state(args.state_file, s),
        )
    finally:
        save_state(args.state_file, state)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
