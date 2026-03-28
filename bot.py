"""
bot.py — entry point. Keep this thin.

Wires up intents, instantiates the repository (one place!),
attaches it to the bot, loads cogs, and starts.

To swap the database later:
    Change TWO lines — the import and the instantiation of player_repo.
    Nothing in cogs/ needs to change.
"""
import asyncio
import discord
from discord.ext import commands

import config
from data.json_store import JsonPlayerRepository
# ↑ SWAP THIS when you move to Postgres:
#   from data.postgres_store import PostgresPlayerRepository

# ── Intents ────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True

# ── Bot instance ───────────────────────────────────────────────────────────
bot = commands.Bot(command_prefix=config.COMMAND_PREFIX, intents=intents)

# ── Repository (dependency injection) ─────────────────────────────────────
# Instantiated once here and attached to the bot so every cog shares
# the same instance — equivalent to a @Singleton @Bean in Spring.
# SWAP THIS LINE when you move to Postgres:
#   bot.player_repo = PostgresPlayerRepository(dsn=config.DATABASE_URL)
bot.player_repo = JsonPlayerRepository(filepath="data/players.json")

# ── Cogs ───────────────────────────────────────────────────────────────────
COGS = [
    "cogs.teams",        # !teams, !teamsize, !reunite
    "cogs.admin",        # !cleanup_teams
    "cogs.leaderboard",  # !win, !leaderboard, !wins, !resetwins
]

# ── Lifecycle ──────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    print(f"   Prefix : {config.COMMAND_PREFIX}")
    print(f"   Cogs   : {', '.join(COGS)}")
    print(f"   Store  : {type(bot.player_repo).__name__}")


@bot.event
async def on_command_error(ctx, error):
    """Global error handler — like @ControllerAdvice in Spring."""
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ Invalid argument. Try `{config.COMMAND_PREFIX}help` for usage.")
    elif isinstance(error, commands.CommandNotFound):
        pass
    else:
        await ctx.send(f"⚠️ An unexpected error occurred: {error}")
        raise error


# ── Startup ────────────────────────────────────────────────────────────────
async def load_cogs():
    for cog in COGS:
        await bot.load_extension(cog)
        print(f"   Loaded cog: {cog}")


async def main():
    async with bot:
        await load_cogs()
        await bot.start(config.TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
