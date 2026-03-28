"""
data/repository.py — abstract base class for player storage.

This is your JPA Repository interface. It defines the contract;
it has no idea how data is actually stored.

To swap to a real database later:
  1. Create a new class, e.g. PostgresPlayerRepository(PlayerRepository)
  2. Implement all the methods below
  3. Change one line in bot.py where the repo is instantiated
  Nothing in cogs/ or anywhere else needs to change.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Player:
    """
    Represents a single user's record.
    Equivalent to a JPA @Entity / model class.
    """
    discord_id: int         # Discord user snowflake ID — the primary key
    display_name: str       # Last known display name (updated on each win)
    wins: int = 0
    games_played: int = 0

    @property
    def win_rate(self) -> float:
        if self.games_played == 0:
            return 0.0
        return self.wins / self.games_played


class PlayerRepository(ABC):
    """
    Abstract interface for player persistence.
    All cog code depends only on this — never on a concrete implementation.
    """

    @abstractmethod
    def get(self, discord_id: int) -> Player | None:
        """Find a player by Discord ID. Returns None if not found."""
        ...

    @abstractmethod
    def get_or_create(self, discord_id: int, display_name: str) -> Player:
        """Return existing player, or create and persist a new one."""
        ...

    @abstractmethod
    def save(self, player: Player) -> None:
        """Persist a player record (insert or update)."""
        ...

    @abstractmethod
    def all(self) -> list[Player]:
        """Return all players, unordered."""
        ...

    # ── Convenience methods (implemented here, not in subclasses) ──────────
    # Like default methods in a Java interface.

    def record_win(self, discord_id: int, display_name: str) -> Player:
        """Increment wins and games_played for a player."""
        player = self.get_or_create(discord_id, display_name)
        player.wins += 1
        player.games_played += 1
        player.display_name = display_name  # keep name fresh
        self.save(player)
        return player

    def record_loss(self, discord_id: int, display_name: str) -> Player:
        """Increment games_played only (loss recorded)."""
        player = self.get_or_create(discord_id, display_name)
        player.games_played += 1
        player.display_name = display_name
        self.save(player)
        return player

    def top(self, n: int = 10) -> list[Player]:
        """Return top-N players sorted by wins descending."""
        return sorted(self.all(), key=lambda p: p.wins, reverse=True)[:n]

    def reset(self, discord_id: int) -> bool:
        """Reset a single player's stats. Returns False if player not found."""
        player = self.get(discord_id)
        if player is None:
            return False
        player.wins = 0
        player.games_played = 0
        self.save(player)
        return True
