import settings
import discord
from discord.ext import commands
import asyncio

from cogs.admin import *
from cogs.faqs import *
from cogs.fun import *
from cogs.memes import *
from cogs.general import *
from cogs.help import *
from cogs.ideas import *
from cogs.iven import *
from cogs.logs import *
from cogs.mod import *
from cogs.minecraft import *
from cogs.voice_channels import *
from utils.packmcmeta import update_mcmeta_info

logger = settings.logging.getLogger("bot")

cogs = [
	DebugCommand, EditCommand, PingCommand, StatusCommands,
	FAQs,
	EnchantCommands, LookForCommand, RandomCommands, DeadChat, TikTokCommand,
	SoyjakCommand, DemotivatorCommand, SpeechbubbleCommand, BruhCommand, GifCommand, ImpactCommand,
	HelpCommand, LinkCommand, Pin, StarterMessage, SyntaxCommand, AskToResolve, Tickets,
	JoinAndLeaveMessage, SayCommand, ServerInfoCommand, BotPing, DeleteBotMessage,
	Logs, IdeaVoteReactions,
	IvenRequests,
	ClearCommand, PunishmentCommands, AutoThreads, AntiSpamBot,
	SnapshotScraper, ColorCommand, FileCommand, MessageFormatter, PackformatCommand,
	CustomVoiceChannels
]
views = [
	LookForView, TiktokImageView,
	GifizeView, StarterMessageLayout,
	CreateTicketMessage, FileLayout,
	IvenRequestMessageLayout, IvenDossier
]


class AntBot(commands.Bot):
	def __init__(self, *, intents: discord.Intents, command_prefix: str):
		super().__init__(intents=intents, command_prefix=commands.when_mentioned_or(command_prefix), case_insensitive=True)

	async def setup_hook(self):
		update_mcmeta_info.start()
		#
		self.remove_command("help")
		for cog in cogs:
			await self.add_cog(cog(self))
		for view in views:
			self.add_view(view())
		await self.tree.sync()
		HelpCog = self.get_cog("HelpCommand")
		HelpCog.all_features.update({command.name: command.aliases for command in sorted(self.commands, key=lambda cmd: cmd.name)})
		del HelpCog.all_features['debug']


		logger.info(f"User: {bot.user} (ID: {bot.user.id})")
		try:
			with open("assets/pfps/online.png", "rb") as file:
				await bot.user.edit(avatar=file.read())
		except:
			logger.warn("pfp ratelimit")

	async def getfetch_user(self, id: int):
		return self.get_user(id) or await self.fetch_user(id)

	async def getfetch_member(self, id: int, guild: discord.Guild):
		return guild.get_member(id) or await guild.fetch_member(id)

intents = discord.Intents.all()
bot = AntBot(command_prefix="!", intents=intents)
# @bot.tree.command()
# async def saygex(Interaction: discord.Interaction):
# 	await Interaction.response.send_message("say gex")

bot.run(settings.DISCORD_API_SECRET, root_logger=True)
