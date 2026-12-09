"""Monitor publicly listed TIE batches and notify a configured Telegram chat."""

import logging
import os
import re
import time
import unicodedata
from dataclasses import dataclass, field

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

URL = "https://www.extranjeriamurcia.com/lotes-recibidos"
LOG = logging.getLogger(__name__)
LOT_PATTERN = re.compile(r"\bHASTA\s+LOTE\s+(\d+)\b", re.IGNORECASE)


def normalize(value: str) -> str:
    return " ".join(
        "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))
        .casefold().split()
    )


def parse_current_lot(html: str, station: str) -> int | None:
    """Return the unambiguous batch number for a named police station."""
    soup = BeautifulSoup(html, "html.parser")
    wanted = normalize(station)
    if not wanted:
        raise ValueError("Station must not be empty")
    numbers = set()
    # Support the original page layout: station and batch in one text node.
    for node in soup.find_all(string=True):
        if node.parent.name in {"script", "style", "noscript"}:
            continue
        text = str(node)
        if re.search(r"(?<!\w)" + re.escape(wanted) + r"(?!\w)", normalize(text)):
            matches = LOT_PATTERN.findall(text)
            if not matches and node.parent.name in {"td", "th"}:
                row = node.find_parent("tr")
                if row is not None:
                    matches = LOT_PATTERN.findall(row.get_text(" ", strip=True))
            numbers.update(map(int, matches))
    return next(iter(numbers)) if len(numbers) == 1 else None


@dataclass(frozen=True)
class Config:
    target_lot: int
    station: str
    token: str = field(repr=False)
    chat_id: str = field(repr=False)
    poll_seconds: int = 28800
    goal_poll_seconds: int = 300
    retry_seconds: int = 600
    goal_repeat_seconds: int = 0

    @classmethod
    def from_env(cls):
        def required(name):
            value = os.getenv(name, "").strip()
            if not value:
                raise ValueError(f"Missing {name}")
            return value

        def integer(name, default=None, minimum=1):
            value = required(name) if default is None else os.getenv(name, str(default))
            try:
                number = int(value)
            except ValueError:
                raise ValueError(f"{name} must be an integer") from None
            if number < minimum:
                raise ValueError(f"{name} must be at least {minimum}")
            return number

        return cls(integer("TARGET_LOT"), required("TARGET_COMISARIA"),
                   required("TELEGRAM_BOT_TOKEN"), required("TELEGRAM_CHAT_ID"),
                   integer("POLL_SECONDS", 28800, 60),
                   integer("GOAL_POLL_SECONDS", 300, 60),
                   integer("RETRY_SECONDS", 600, 60),
                   integer("GOAL_REPEAT_SECONDS", 0, 0))


def get_current_lot(session: requests.Session, station: str) -> int | None:
    response = session.get(URL, timeout=(5, 20))
    response.raise_for_status()
    return parse_current_lot(response.text, station)


def send_telegram_notification(session: requests.Session, config: Config, message: str):
    """Send plain text and avoid exposing Telegram credentials in error logs."""
    try:
        response = session.post(
            f"https://api.telegram.org/bot{config.token}/sendMessage",
            json={"chat_id": config.chat_id, "text": message}, timeout=(5, 20),
        )
        if response.status_code != 200 or response.json().get("ok") is not True:
            raise RuntimeError("Telegram rejected the message")
    except (requests.RequestException, ValueError):
        raise RuntimeError("Telegram request failed") from None


@dataclass
class NotificationState:
    last_goal_alert: float | None = None

    def should_notify(self, lot: int, config: Config, now: float) -> bool:
        if lot < config.target_lot:
            self.last_goal_alert = None
            return True
        return self.last_goal_alert is None or (
            config.goal_repeat_seconds > 0
            and now - self.last_goal_alert >= config.goal_repeat_seconds
        )

    def mark_sent(self, lot: int, config: Config, now: float):
        if lot >= config.target_lot:
            self.last_goal_alert = now


def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = Config.from_env()
    except ValueError as exc:
        LOG.error("Invalid configuration: %s", exc)
        return 2
    state = NotificationState()
    with requests.Session() as session:
        session.headers.update({"User-Agent": "Lotify/1.0 (public TIE batch monitor)"})
        while True:
            delay = config.retry_seconds
            try:
                lot = get_current_lot(session, config.station)
                if lot is None:
                    LOG.warning("No unambiguous batch found; check source format and station")
                    delay = config.poll_seconds
                else:
                    reached = lot >= config.target_lot
                    delay = config.goal_poll_seconds if reached else config.poll_seconds
                    now = time.monotonic()
                    if state.should_notify(lot, config, now):
                        status = "Objetivo alcanzado" if reached else "Objetivo pendiente"
                        send_telegram_notification(session, config,
                            f"{status}\nComisaría: {config.station}\nLote actual: {lot}\nObjetivo: {config.target_lot}")
                        state.mark_sent(lot, config, now)
                    LOG.info("Batch %s; target reached: %s", lot, reached)
            except (requests.RequestException, RuntimeError) as exc:
                LOG.warning("Monitoring cycle failed (%s); retrying", type(exc).__name__)
                delay = config.retry_seconds
            time.sleep(delay)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        pass
