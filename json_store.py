"""
data/json_store.py — JSON file-backed implementation of PlayerRepository.

This is your "dev/local" persistence layer, like an in-memory H2 database
in Spring Boot tests — good enough to develop against, trivially replaceable.

File format (data/players.json):
{
  "123456789": { "discord_id": 123456789, "display_name": "Alice", "wins": 5, "games_played": 8 },
  "987654321": { "discord_id": 987654321, "display_name": "Bob",   "wins": 2, "games_played": 4 }
}

To swap to Postgres later, create PostgresPlayerRepository(PlayerRepository)
and change one line in bot.py. This file is never imported by cogs/.
"""
import json
import os
from pathlib import Path

from data.repository import Player, PlayerRepository


class JsonPlayerRepository(PlayerRepository):
    """Stores player records as JSON on disk."""

    def __init__(self, filepath: str = "data/players.json") -> None:
        self._path = Path(filepath)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # In-memory cache — loaded once at startup, written on every save
        self._cache: dict[int, Player] = self._load()

    # ── Persistence ────────────────────────────────────────────────────────

    def _load(self) -> dict[int, Player]:
        if not self._path.exists():
            return {}
        with open(self._path, "r", encoding="utf-8") as f:
            raw: dict = json.load(f)
        return {
            int(k): Player(**v) for k, v in raw.items()
        }

    def _flush(self) -> None:
        """Write the full cache to disk. Called after every mutation."""
        data = {
            str(pid): {
                "discord_id": p.discord_id,
                "display_name": p.display_name,
                "wins": p.wins,
                "games_played": p.games_played,
            }
            for pid, p in self._cache.items()
        }
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    # ── PlayerRepository interface ─────────────────────────────────────────

    def get(self, discord_id: int) -> Player | None:
        return self._cache.get(discord_id)

    def get_or_create(self, discord_id: int, display_name: str) -> Player:
        if discord_id not in self._cache:
            player = Player(discord_id=discord_id, display_name=display_name)
            self._cache[discord_id] = player
            self._flush()
        return self._cache[discord_id]

    def save(self, player: Player) -> None:
        self._cache[player.discord_id] = player
        self._flush()

    def all(self) -> list[Player]:
        return list(self._cache.values())
