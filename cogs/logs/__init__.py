from posix import access

import discord
from discord.ext import commands
from discord import ui
from discord.ui.text_display import TextDisplay
from discord.utils import MISSING

from datetime import datetime, timedelta, timezone
from pymongo.mongo_client import MongoClient

from settings import LOGS_CHANNEL_ID, DMS_LOGS_GUILD_ID, GUILD, CREATE_VC_CHANNEL_ID, MONGO_URI
from utils import LazyLayout, Emojis, no_ping, no_color, fake_send, DB
from cogs.mod.punishments import recent_bans

command_statistics = MongoClient(MONGO_URI).antbot.command_statistics


class Logs(commands.Cog, name="no_help_logs"):
	def __init__(self, bot):
		self.bot = bot

	@commands.Cog.listener(name="on_member_update")
	async def nick_changed(self, before, after):
		if after.guild.id == GUILD and before.nick != after.nick:
			embed = discord.Embed(title=f"{Emojis.user} Ник обновлён", color=no_color)
			embed.set_author(name=after.name, icon_url=after.display_avatar.url)
			embed.add_field(name="До", value=before.display_name)
			embed.add_field(name="После", value=after.display_name)
			embed.add_field(name="Участник", value=after.mention, inline=False)
			#
			log_channel = await self.bot.fetch_channel(LOGS_CHANNEL_ID)
			await log_channel.send(embed=embed)

	@commands.Cog.listener(name="on_voice_state_update")
	async def voice_event(self, member, before, after):
		if member.guild.id == GUILD:
			if before.channel != after.channel and after.channel != None and after.channel.id != CREATE_VC_CHANNEL_ID:
				embed = discord.Embed(title=f"{Emojis.vc_joined} Участник зашёл в гк", color=no_color)
				embed.set_author(name=member.name, icon_url=member.display_avatar.url)
				embed.add_field(name="Канал", value=f"{after.channel.name} ({after.channel.mention})")
			elif not after.channel:
				embed = discord.Embed(title=f"{Emojis.vc_left} Участник покинул гк", color=no_color)
				embed.set_author(name=member.name, icon_url=member.display_avatar.url)
				embed.add_field(name="Канал", value=f"{before.channel.name} ({before.channel.mention})")
			else:return
			#
			log_channel = await self.bot.fetch_channel(LOGS_CHANNEL_ID)
			await log_channel.send(embed=embed)

	@commands.Cog.listener(name="on_message_edit")
	async def edited(self, before, after):
		if after.guild and after.guild.id == GUILD and after.author.id != self.bot.user.id and before.content != after.content\
		and not isinstance(after.channel, discord.DMChannel):
			# Build ebmed
			embed = discord.Embed(title=f"{Emojis.edited_msg} Сообщение отредактировано", color=no_color)
			embed.set_author(icon_url=after.author.display_avatar.url, name=after.author.name)
			embed.add_field(name="Автор", value=after.author.mention)
			embed.add_field(name="Канал", value=after.channel.jump_url)
			embed.add_field(name="До", value=before.content[:1021] + ("..." if len(before.content) >= 1024 else ""),
				inline=False)
			embed.add_field(name="После", value=after.content[:1021] + ("..." if len(after.content) >= 1024 else ""),
				inline=False)
			#
			log_channel = await self.bot.fetch_channel(LOGS_CHANNEL_ID)
			await log_channel.send(embed=embed, view=JumpMessage(after.jump_url))


	@commands.Cog.listener(name="on_message_delete")
	async def deleted(self, msg):
		if msg.guild.id != GUILD:return
		if msg.author.id != self.bot.user.id and not isinstance(msg.channel, discord.DMChannel):
			# Getting files from message
			if msg.attachments != None:
				files = []
				for attachment in msg.attachments:
					files.append(await attachment.to_file())
			else:
				files = MISSING
			# Deleter
			now = datetime.now(timezone.utc)
			deleter = msg.author.mention
			guild = await self.bot.fetch_guild(GUILD)
			async for entry in guild.audit_logs(limit=5):
				if entry.action == discord.AuditLogAction.message_delete and entry.target.id == msg.author.id and\
				abs(now - entry.created_at) <= timedelta(seconds=1):
					deleter = entry.user.mention
			# Build ebmed
			embed = discord.Embed(title=f"{Emojis.deleted_msg} Сообщение удалено", color=no_color)
			embed.set_author(icon_url=msg.author.display_avatar.url, name=msg.author.name)
			embed.add_field(name="Автор", value=msg.author.mention)
			embed.add_field(name="Удалитель", value=deleter)
			embed.add_field(name="Канал", value=msg.channel.jump_url)
			embed.add_field(name="Содержимое", value=msg.content[:1021] + ("..." if len(msg.content) >= 1024 else ""), inline=False)
			#
			log_channel = await self.bot.fetch_channel(LOGS_CHANNEL_ID)
			await log_channel.send(embed=embed, files=files)


	@commands.Cog.listener("on_member_ban")
	async def on_memeber_ban(self, guild: discord.Guild, member: discord.Member):
		if guild.id != GUILD:
			return

		moderator = reason = None
		async for entry in guild.audit_logs(limit=5):
			if entry.action == discord.AuditLogAction.ban and entry.target.id == member.id:
				moderator = entry.user.id
				reason = entry.reason
				if entry.user.id == self.bot.user.id and member.id in recent_bans:
					moderator = recent_bans[member.id]
				break
		ban_layout = LazyLayout(
			ui.Section(
				f"# {Emojis.ban} Участник забанен\n"
				f"**Забаненый**\n{member.name}({member.mention} / {member.id})\n"
				+("" if not moderator else f"**Модератор**\n<@{moderator}>\n")
				+("" if not reason else f"**Причина**\n{reason}"),
				accessory=ui.Thumbnail(media=member.display_avatar.url)
			)
		)
		log_channel = await self.bot.fetch_channel(LOGS_CHANNEL_ID)
		await log_channel.send(view=ban_layout, allowed_mentions=no_ping)
		recent_bans.pop(member.id, None)

	#dms
	@commands.Cog.listener(name="on_message")
	async def dms(self, msg: discord.Message):
		channel = msg.channel
		if isinstance(channel, discord.DMChannel):
			if not channel.recipient:
				channel = await self.bot.fetch_channel(msg.channel.id)
			dm_author_id = channel.recipient.id
			dm_log_channel = await DB.DMs.get_channel(dm_author_id, self.bot)
			await fake_send(msg.author, dm_log_channel, msg.content, msg.attachments, msg.embeds)

	@commands.Cog.listener(name="on_message")
	async def send2dms(self, msg):
		if msg.guild != None and msg.guild.id == DMS_LOGS_GUILD_ID and not msg.author.bot:
			target_user = await self.bot.fetch_user(int(msg.channel.topic))
			if msg.attachments != None:
				files = []
				for attachment in msg.attachments:
					files.append(await attachment.to_file())
			else:
				files = MISSING
			await target_user.send(msg.content, files=files)

	#commands usage
	@commands.Cog.listener(name="on_command")
	async def command_used(self, ctx):
		command_statistics.update_one({"_id": ctx.command.name}, {"$inc": {"uses": 1}}, upsert=True)



class JumpMessage(discord.ui.View):
	def __init__(self, msg_link):
		super().__init__()
		self.add_item(discord.ui.Button(
			label="Перейти к сообщению",
			emoji=f"{Emojis.link}",
			url=msg_link
		))
