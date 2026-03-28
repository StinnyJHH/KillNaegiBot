"""
cogs/leaderboard.py — leaderboard and win-tracking commands.

Commands:
    !win @user [@user …]   — manually record a win for one or more players
    !leaderboard [n]       — show top-N players by wins (default 10)
    !wins [@user]          — show stats for a user (defaults to yourself)
    !resetwins @user       — reset a single player's stats (mod only)
"""
import discord
from discord.ext import commands

from data.repository import PlayerRepository


class LeaderboardCog(commands.Cog, name="Leaderboard"):
    """Win tracking and leaderboard commands."""

    def __init__(self, bot: commands.Bot, repo: PlayerRepository) -> None:
        self.bot = bot
        self.repo = repo  # injected — no idea if it's JSON, Postgres, etc.

    # ── Commands ───────────────────────────────────────────────────────────

    @commands.command(name="win")
    @commands.has_permissions(move_members=True)
    async def record_win(self, ctx: commands.Context, *members: discord.Member):
        """
        Record a win for one or more players.

        Usage:
            !win @Alice
            !win @Alice @Bob @Charlie
        """
        if not members:
            return await ctx.send("❌ Mention at least one player. Example: `!win @Alice`")

        lines = []
        for member in members:
            if member.bot:
                continue
            player = self.repo.record_win(member.id, member.display_name)
            lines.append(f"• **{member.display_name}** — {player.wins} win(s) total")

        if not lines:
            return await ctx.send("❌ No valid (non-bot) players mentioned.")

        embed = discord.Embed(
            title="🏆 Win Recorded!",
            description="\n".join(lines),
            color=discord.Color.gold(),
        )
        await ctx.send(embed=embed)

    @commands.command(name="leaderboard", aliases=["lb", "top"])
    async def leaderboard(self, ctx: commands.Context, top_n: int = 10):
        """
        Show the top players by wins.

        Usage:
            !leaderboard       → top 10
            !leaderboard 5     → top 5
            !lb                → alias
        """
        top_n = max(1, min(top_n, 25))  # clamp between 1 and 25
        players = self.repo.top(top_n)

        if not players:
            return await ctx.send("ℹ️ No players recorded yet. Use `!win @player` to start tracking.")

        medals = {1: "🥇", 2: "🥈", 3: "🥉"}
        lines = []
        for rank, player in enumerate(players, start=1):
            medal = medals.get(rank, f"`#{rank}`")
            win_rate = f"{player.win_rate:.0%}" if player.games_played > 0 else "—"
            lines.append(
                f"{medal} **{player.display_name}** — "
                f"{player.wins}W / {player.games_played}G ({win_rate})"
            )

        embed = discord.Embed(
            title=f"🏆 Leaderboard — Top {len(players)}",
            description="\n".join(lines),
            color=discord.Color.gold(),
        )
        embed.set_footer(text="Use !wins @player for individual stats")
        await ctx.send(embed=embed)

    @commands.command(name="wins")
    async def wins(self, ctx: commands.Context, member: discord.Member = None):
        """
        Show stats for a player.

        Usage:
            !wins          → your own stats
            !wins @Alice   → Alice's stats
        """
        target = member or ctx.author
        player = self.repo.get(target.id)

        if player is None:
            return await ctx.send(
                f"ℹ️ **{target.display_name}** has no recorded games yet."
            )

        rank_position = None
        all_sorted = self.repo.top(n=9999)
        for i, p in enumerate(all_sorted, start=1):
            if p.discord_id == target.id:
                rank_position = i
                break

        win_rate = f"{player.win_rate:.0%}" if player.games_played > 0 else "—"

        embed = discord.Embed(
            title=f"📊 {player.display_name}'s Stats",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Wins", value=str(player.wins), inline=True)
        embed.add_field(name="Games Played", value=str(player.games_played), inline=True)
        embed.add_field(name="Win Rate", value=win_rate, inline=True)
        if rank_position:
            embed.add_field(name="Leaderboard Rank", value=f"#{rank_position}", inline=True)

        await ctx.send(embed=embed)

    @commands.command(name="resetwins")
    @commands.has_permissions(administrator=True)
    async def reset_wins(self, ctx: commands.Context, member: discord.Member):
        """
        Reset a player's win/game stats. Admin only.

        Usage:
            !resetwins @Alice
        """
        success = self.repo.reset(member.id)
        if success:
            await ctx.send(f"✅ Reset stats for **{member.display_name}**.")
        else:
            await ctx.send(f"ℹ️ **{member.display_name}** has no stats to reset.")


async def setup(bot: commands.Bot) -> None:
    # The repo is attached to the bot instance so all cogs share the same one.
    # This is constructor injection — same idea as @Autowired in Spring.
    await bot.add_cog(LeaderboardCog(bot, bot.player_repo))
