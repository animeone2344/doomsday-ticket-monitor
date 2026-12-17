
import json
import os
import urllib.request
import urllib.error
from pathlib import Path

API_URL = (
    "https://api.kichole.com/inventory/api/shows"
    "?movieId=644a3bb9-0dca-4b45-87b4-f86c90936dc5"
)

DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_URL"]

TARGET_DATES = {
    "2026-12-21",
    "2026-12-22",
    "2026-12-23",
}

STATE_FILE = Path("state.json")


def fetch_shows():
    request = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("data", "shows", "results"):
            if isinstance(data.get(key), list):
                return data[key]

    raise ValueError("Unexpected API response format")


def is_available(show):
    status = str(show.get("status", "")).strip().lower()

    try:
        seats = int(show.get("availableSeats", 0))
    except (TypeError, ValueError):
        seats = 0

    return status in {"selling", "available"} and seats > 0


def show_key(show):
    return str(
        show.get("id")
        or show.get("showId")
        or "|".join([
            str(show.get("date", "")),
            str(show.get("time", "")),
            str(show.get("venueId", "")),
            str(show.get("hallId", ""))
        ])
    )


def send_discord(message):
    payload = json.dumps({
        "content": message
    }).encode("utf-8")

    request = urllib.request.Request(
        DISCORD_WEBHOOK,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status not in (200, 204):
            raise RuntimeError("Discord notification failed")


def load_state():
    if not STATE_FILE.exists():
        return {}

    try:
        return json.loads(STATE_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def main():
    print("Checking Star Cineplex...")

    shows = fetch_shows()
    previous = load_state()
    current = {}

    alerts = []

    for show in shows:
        date = str(show.get("date", ""))

        if date not in TARGET_DATES:
            continue

        key = show_key(show)
        available = is_available(show)

        current[key] = available

        if available and not previous.get(key, False):
            alerts.append(show)

    for show in alerts:
        message = (
            "🎟️ **AVENGERS: DOOMSDAY TICKET ALERT!**\n\n"
            f"📅 Date: {show.get('date', 'Unknown')}\n"
            f"🕒 Time: {show.get('time', 'Unknown')}\n"
            f"🎬 Format: {show.get('format', 'Unknown')}\n"
            f"📍 Venue ID: {show.get('venueId', 'Unknown')}\n"
            f"💺 Available seats: {show.get('availableSeats', 'Unknown')}\n\n"
            "Tickets may be available! Check Star Cineplex immediately:\n"
            "https://starcineplex.com/movies/avengers-doomsday#showtimes"
        )

        send_discord(message)
        print("Discord alert sent:", show_key(show))

    STATE_FILE.write_text(
        json.dumps(current, indent=2),
        encoding="utf-8"
    )

    print(
        f"Checked {len(shows)} records. "
        f"{len(alerts)} new availability alerts."
    )


if __name__ == "__main__":
    send_discord("🧪 TEST ALERT: Avengers: Doomsday ticket monitor Discord connection is working!")
    main()
