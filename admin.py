
Writing a discord bot. get me set up where a bunch of users are in a voice channel and with a command I can divide them to teams and move the people accordingly to teams

6:27 PM

Check available skills
Check available skills
Here's a complete Discord bot setup for team division and voice channel management.


Created 3 files, read a file
Created 3 files, read a file
Here's your team bot. Three commands:

Command	What it does
!teams 2	Splits everyone in your VC into 2 random teams, creates "Team 1" / "Team 2" channels, and moves players
!teams 3	Same, but 3 teams — works for any number
!reunite	Pulls everyone from all Team channels back into your current VC
!cleanup_teams	Deletes any empty "Team N" voice channels
Setup:

bash
pip install -r requirements.txt

# Copy .env.example → .env and paste your token
DISCORD_TOKEN=your_token_here

python bot.py
Bot permissions needed (when generating your invite link via Discord Developer Portal):

Move Members — to shuffle people between VCs
Manage Channels — for !cleanup_teams to delete empty channels
Send Messages + Embed Links — for the response embeds
A few things to note:

The bot must join a server where it has those permissions, and you need Move Members permission to run !teams and !reunite
Team channels are created inside the same category as the source channel, keeping things organized
The bot skips bot accounts — only real users get moved
If a move fails (user left, permissions issue), it notes that in the embed rather than crashing
Want me to add anything — like captain picking, role-based team assignment, a !teams slash command version, or a rematch shuffle?

Bot
PY 
Requirements
TXT 
.env
EXAMPLE 
if theres not enough people lets say 15, then it should create 3 teams of 4and a team of 3. if there's 14, then 2 teams of 4 and 2 teams of 3. similar logic for teams of 3

6:35 PM
The current logic already handles uneven splits correctly via i % num_teams — but let me verify and also make the embed clearly show team sizes so it's transparent to users.

Actually, let me re-read the current logic: teams[i % num_teams].append(member) with 15 members and 4 teams gives teams of 4, 4, 4, 3 — that's correct. But your example says 15 people → 3 teams of 4 + 1 team of 3, which means 4 teams total, not 3. So the real ask is: auto-calculate the number of teams based on a target team size.

Let me add a !teamsize command for that:


Viewed a file, edited a file, read a file
Viewed a file, edited a file, read a file
The key change is the distribute_members() function, which uses divmod to split cleanly:

python
base, remainder = divmod(len(members), num_teams)
# remainder teams get (base+1), the rest get base
This guarantees sizes never differ by more than 1, and larger teams always come first. Here's how it plays out:

Players	Command	Teams
15	!teams 4	4+4+4+3
14	!teams 4	4+4+3+3
10	!teams 3	4+3+3
9	!teams 3	3+3+3
The new !teamsize command lets you think in target size instead of number of teams — it uses round(total / target_size) to figure out how many teams to make:

Players	Command	Result
15	!teamsize 4	4 teams → 4+4+4+3
14	!teamsize 4	4 teams → 4+4+3+3
10	!teamsize 3	3 teams → 4+3+3
7	!teamsize 3	2 teams → 4+3
The embed now also shows a breakdown like "3×4 + 1×3" so it's immediately clear what happened.

Bot
PY 
explain this project setup to a java dev. Does everything need to be in one file? I want some organization

6:41 PM
Quick answers first: no, you don't need one file — and yes, you should split it up. Here's how a Java dev would think about this:

The Python equivalent of your instincts are right. In Java you'd have packages, classes, maybe a service layer. Python does this with modules (files) and packages (folders with an __init__.py). A commands/ folder is your equivalent of a commands package.

Here's a clean structure:

team-bot/
├── bot.py              # Entry point — like your main() class
├── config.py           # Constants/env vars — like a Config or AppProperties class
├── .env                # Secrets (never commit) — like application.properties
├── requirements.txt    # Dependencies — like pom.xml or build.gradle
│
└── cogs/               # "Cogs" = Discord's word for command modules
    ├── __init__.py     # Makes this a package (can be empty) — like package-info.java
    ├── teams.py        # All team/division logic — like TeamsService + TeamsController
    └── admin.py        # Cleanup, mod commands — like AdminController
The Cog system is Discord.py's built-in way to organize commands into classes — think of each Cog as a @RestController that groups related commands. You register them in bot.py like loading modules at startup.

Here's what each file does:

bot.py — thin entry point, just wires things up:

python
# Like SpringApplication.run() — just boots the app
bot = commands.Bot(...)
bot.load_extension("cogs.teams")   # registers TeamsCommands
bot.load_extension("cogs.admin")   # registers AdminCommands
bot.run(config.TOKEN)
config.py — all your env vars in one place:

python
import os
from dotenv import load_dotenv
load_dotenv()
TOKEN = os.environ["DISCORD_TOKEN"]
cogs/teams.py — a class that holds all team commands:

python
class TeamsCog(commands.Cog):   # like a @Component class
    @commands.command()
    async def teams(self, ctx, num_teams: int):  # like a @PostMapping method
        ...

async def setup(bot):           # called by load_extension — like @Bean registration
    await bot.add_cog(TeamsCog(bot))
Key Python-vs-Java concepts to know:

Java	Python
package com.mybot.commands	folder cogs/ with __init__.py
@Component / @Service	just a class, no annotation needed
pom.xml / build.gradle	requirements.txt + pip
application.properties	.env + python-dotenv
interface	not really needed; duck typing
private void foo()	def _foo(self): (underscore = convention for private)
Want me to refactor the bot into this structure with all three files written out?

yes

6:41 PM

Read current bot.py to extract all logic
Read current bot.py to extract all logic
Now I'll write all five files cleanly.


Created 5 files, edited a file
Created 5 files, edited a file

config.py - env/constants
config.py

cogs/__init__.py
__init__.py

cogs/teams.py - team commands cog
teams.py

cogs/admin.py - admin/cleanup commands cog
admin.py

bot.py - thin entry point
bot.py

Replace entire bot.py with clean entry point

bot.py
+12
-4
Done
Rather than surgically patching the old bot.py, let me just write it fresh:


Ran a command, read a file
Ran a command, read a file
Here's the full structure:

team-bot/
├── bot.py              ← main() — boots the bot, loads cogs, global error handler
├── config.py           ← application.properties — all env vars in one place
├── .env                ← secrets, never commit
├── requirements.txt
└── cogs/
    ├── __init__.py     ← empty, makes cogs/ a package
    ├── teams.py        ← TeamsService + TeamsController (!teams, !teamsize, !reunite)
    └── admin.py        ← AdminController (!cleanup_teams)
How the Java analogies land in practice:

config.py — reads .env once at startup, just like @Value or application.properties. Every other file does import config instead of touching os.environ directly.
TeamsCog class — the __init__(self, bot) is your constructor injection. The _distribute, _get_or_create_channel, and _execute_teams methods are private helpers (underscore convention). The @commands.command methods are your public API — like @GetMapping / @PostMapping.
setup(bot) at the bottom of each cog — this is called by bot.load_extension("cogs.teams") in bot.py. It's the equivalent of Spring registering a @Bean. You add a new cog by writing the file and adding one line to the COGS list in bot.py — nothing else needs to change.
on_command_error in bot.py — global @ControllerAdvice. Each cog could also define its own cog_command_error for local handling if needed.
Bot
PY 
Config
PY 
Teams
PY 
Admin
PY 
init
PY 


Want to be notified when Claude responds?



Claude is AI and can make mistakes. Please double-check responses.
Admin · PY
Copied
Copy

"""
cogs/admin.py — server-management / mod commands.
 
Separated from teams.py for the same reason you'd split
AdminController from TeamsController in Spring.
"""
import discord
from discord.ext import commands
 
import config
 
 
class AdminCog(commands.Cog, name="Admin"):
    """Moderation and housekeeping commands."""
 
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
 
    @commands.command(name="cleanup_teams")
    @commands.has_permissions(manage_channels=True)
    async def cleanup_teams(self, ctx: commands.Context):
        """
        Delete all empty team voice channels (e.g. "Team 1", "Team 2", …).
 
        Usage:
            !cleanup_teams
        """
        prefix = config.TEAM_CHANNEL_PREFIX
        deleted = []
 
        for ch in ctx.guild.voice_channels:
            if ch.name.startswith(f"{prefix} ") and len(ch.members) == 0:
                await ch.delete(reason=f"Cleaned up by {ctx.author}")
                deleted.append(ch.name)
 
        if deleted:
            await ctx.send(f"🗑️ Deleted empty team channels: {', '.join(deleted)}")
        else:
            await ctx.send("ℹ️ No empty team channels to clean up.")
 
 
async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AdminCog(bot))
 
