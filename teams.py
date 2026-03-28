"""
cogs/teams.py — team-splitting commands.

Think of this file as two things merged:
  • A @Service   → the private helper methods (_distribute, _get_or_create_channel, _execute_teams)
  • A @Controller → the public @bot.command methods (teams, teamsize, reunite)

The repo is injected via __init__ — same as @Autowired in Spring.
Cog code never touches the DB directly; it goes through the repository interface.
"""
import random
import discord
from discord.ext import commands

import config
from data.repository import PlayerRepository


class TeamsCog(commands.Cog, name="Teams"):
    """Commands for splitting a voice channel into balanced teams."""

    def __init__(self, bot: commands.Bot, repo: PlayerRepository) -> None:
        self.bot = bot
        self.repo = repo

    # ── Private helpers ────────────────────────────────────────────────────

    def _distribute(self, members: list, num_teams: int) -> list[list]:
        """
        Randomly shuffle and split into num_teams balanced lists.
        Sizes differ by at most 1; larger teams come first.

          15 members, 4 teams → [4, 4, 4, 3]
          14 members, 4 teams → [4, 4, 3, 3]
          10 members, 3 teams → [4, 3, 3]
        """
        members = list(members)
        random.shuffle(members)
        base, remainder = divmod(len(members), num_teams)
        teams, idx = [], 0
        for t in range(num_teams):
            size = base + (1 if t < remainder else 0)
            teams.append(members[idx : idx + size])
            idx += size
        return teams

    async def _get_or_create_channel(
        self, guild: discord.Guild, name: str, category=None
    ) -> discord.VoiceChannel:
        existing = discord.utils.get(guild.voice_channels, name=name)
        return existing or await guild.create_voice_channel(name, category=category)

    def _size_breakdown(self, teams: list[list]) -> str:
        """e.g. "3×4 + 1×3" """
        counts: dict[int, int] = {}
        for t in teams:
            counts[len(t)] = counts.get(len(t), 0) + 1
        return " + ".join(
            f"{count}×{size}" for size, count in sorted(counts.items(), reverse=True)
        )

    def _register_game(self, teams: list[list]) -> None:
        """
        Record every player as having played a game.
        Wins are NOT recorded here — use !win after the match.
        Every member across all teams gets games_played incremented.
        """
        for team in teams:
            for member in team:
                if not member.bot:
                    self.repo.record_loss(member.id, member.display_name)
                    # record_loss just increments games_played — naming is a bit
                    # misleading here, but it's the right call before the match
                    # is decided. Wins get added on top via !win.

    async def _execute_teams(self, ctx: commands.Context, num_teams: int, label: str):
        """Core logic shared by !teams and !teamsize."""
        if not ctx.author.voice or not ctx.author.voice.channel:
            return await ctx.send("❌ You must be in a voice channel to use this command.")

        source: discord.VoiceChannel = ctx.author.voice.channel
        members = [m for m in source.members if not m.bot]

        if not members:
            return await ctx.send("❌ No non-bot members found in your voice channel.")
        if num_teams < 2:
            return await ctx.send("❌ Number of teams must be at least 2.")
        if num_teams > len(members):
            return await ctx.send(
                f"❌ Can't make {num_teams} teams with only {len(members)} player(s)."
            )

        teams = self._distribute(members, num_teams)
        breakdown = self._size_breakdown(teams)

        # Register all players as having participated in a game
        self._register_game(teams)

        embed = discord.Embed(
            title="🎮 Teams Formed!",
            color=discord.Color.blurple(),
            description=(
                f"**{len(members)}** players from **{source.name}** "
                f"→ **{num_teams}** teams ({breakdown})\n*{label}*\n\n"
                f"After the match, use `!win @player` to record winners."
            ),
        )

        for idx, team in enumerate(teams, start=1):
            channel_name = f"{config.TEAM_CHANNEL_PREFIX} {idx}"
            team_channel = await self._get_or_create_channel(
                ctx.guild, channel_name, category=source.category
            )

            lines = []
            for member in team:
                try:
                    await member.move_to(team_channel)
                    lines.append(f"• {member.display_name}")
                except discord.Forbidden:
                    lines.append(f"• {member.display_name} *(move failed)*")

            embed.add_field(
                name=f"🔵 {channel_name} ({len(team)}) — {team_channel.mention}",
                value="\n".join(lines) or "*(empty)*",
                inline=True,
            )

        embed.set_footer(
            text="!reunite to bring everyone back  •  !cleanup_teams to delete empty channels"
        )
        await ctx.send(embed=embed)

    # ── Public commands ────────────────────────────────────────────────────

    @commands.command(name="teams")
    @commands.has_permissions(move_members=True)
    async def make_teams(self, ctx: commands.Context, num_teams: int = 2):
        """
        Split everyone in your voice channel into N balanced teams.

        Usage:
            !teams 2   → 2 teams
            !teams 4   → 4 teams  (15 players → 4+4+4+3)
        """
        await self._execute_teams(ctx, num_teams, f"Requested: {num_teams} teams")

    @commands.command(name="teamsize")
    @commands.has_permissions(move_members=True)
    async def make_teams_by_size(self, ctx: commands.Context, target_size: int):
        """
        Split everyone into teams of ~<target_size> players.

        Usage:
            !teamsize 4   → teams of ~4  (15 players → 4 teams: 4+4+4+3)
            !teamsize 3   → teams of ~3  (10 players → 3 teams: 4+3+3)
        """
        if not ctx.author.voice or not ctx.author.voice.channel:
            return await ctx.send("❌ You must be in a voice channel to use this command.")

        source: discord.VoiceChannel = ctx.author.voice.channel
        members = [m for m in source.members if not m.bot]

        if not members:
            return await ctx.send("❌ No non-bot members found in your voice channel.")
        if target_size < 2:
            return await ctx.send("❌ Target team size must be at least 2.")
        if target_size > len(members):
            return await ctx.send(
                f"❌ Target size {target_size} is larger than the {len(members)} players present."
            )

        num_teams = max(2, round(len(members) / target_size))
        await self._execute_teams(
            ctx, num_teams, f"Target size: ~{target_size} per team → {num_teams} teams"
        )

    @commands.command(name="reunite")
    @commands.has_permissions(move_members=True)
    async def reunite(self, ctx: commands.Context, *, channel_name: str = None):
        """
        Move everyone from team channels back into one channel.

        Usage:
            !reunite              → moves to your current voice channel
            !reunite General      → moves to channel named "General"
        """
        if channel_name:
            target = discord.utils.get(ctx.guild.voice_channels, name=channel_name)
            if not target:
                return await ctx.send(f"❌ Voice channel **{channel_name}** not found.")
        else:
            if not ctx.author.voice or not ctx.author.voice.channel:
                return await ctx.send(
                    "❌ You must be in a voice channel, or specify a target channel name."
                )
            target = ctx.author.voice.channel

        prefix = config.TEAM_CHANNEL_PREFIX
        team_channels = [
            ch for ch in ctx.guild.voice_channels if ch.name.startswith(f"{prefix} ")
        ]

        moved = 0
        for ch in team_channels:
            for member in list(ch.members):
                if not member.bot:
                    try:
                        await member.move_to(target)
                        moved += 1
                    except discord.Forbidden:
                        pass

        suffix = " No players were in team channels." if moved == 0 else ""
        await ctx.send(f"✅ Reunited **{moved}** player(s) in **{target.name}**.{suffix}")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TeamsCog(bot, bot.player_repo))
