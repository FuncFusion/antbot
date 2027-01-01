import discord
from discord.ext import commands

from settings import HELP_FORUM_ID, CREATIONS_FORUM_ID, LOOK_FOR_CHANNEL_ID, MONGO_URI
from utils import Emojis, no_ping, get_help_thread_author, mongo_client

pin_aliases = ["пин", "закреп", "закрепи", "закрепить", "закрепите", ":pushpin:", "pushpin", "📌", "📍", "<:pushpin:1270666437496799254>"]
db = mongo_client.look_for

class Pin(commands.Cog):
	def __init__(self, bot):
		self.bot = bot

	@commands.Cog.listener("on_raw_reaction_add")
	async def react_to_pin(self, reaction: discord.RawReactionActionEvent):
		chnl = self.bot.get_channel(reaction.channel_id)
		if isinstance(chnl, discord.Thread) and chnl.parent_id in [HELP_FORUM_ID, CREATIONS_FORUM_ID, LOOK_FOR_CHANNEL_ID] \
			and reaction.emoji.name == "📌":
			msg = await chnl.fetch_message(reaction.message_id)

			post_author_id = None
			if chnl.parent_id == HELP_FORUM_ID:
				supposed_author = await get_help_thread_author(msg)
				if supposed_author:
					post_author_id = supposed_author.id
				else:
					post_author_id = chnl.owner_id
			elif chnl.parent_id == LOOK_FOR_CHANNEL_ID:
				lookfor_post = await db.find_one({"_id": chnl.id})
				if lookfor_post: post_author_id = lookfor_post["author_id"]
			else:
				init_message  = await chnl.fetch_message(reaction.channel_id)
				post_author_id = init_message.author.id

			if reaction.member.id == post_author_id or chnl.permissions_for(reaction.member).manage_messages:
				await msg.pin()

	@commands.Cog.listener("on_message")
	async def message_pin(self, msg: discord.Message):
		if isinstance(msg.channel, discord.Thread) and msg.channel.parent_id in (HELP_FORUM_ID, CREATIONS_FORUM_ID, LOOK_FOR_CHANNEL_ID) \
		and not msg.author.bot:

			if msg.content.strip().lower() not in pin_aliases:
				return

			post_author = None
			if msg.channel.parent_id == HELP_FORUM_ID:
				post_author = await get_help_thread_author(msg)

			if (msg.author == msg.channel.owner or msg.author == post_author or msg.author.guild_permissions.manage_messages):
				try:
					replied_msg = await msg.channel.fetch_message(msg.reference.message_id)
					if replied_msg.pinned:
						await replied_msg.unpin()
					else:
						await replied_msg.pin()
					await msg.delete()
				except:
					await msg.reply(f"{Emojis.exclamation_mark} Ответьте на сообщение которе хотите закрепить/открепить",
						allowed_mentions=no_ping, delete_after=5)
