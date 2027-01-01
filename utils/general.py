import discord
from discord.ext import commands

from typing import Union
import traceback

from settings import BOT_COMMANDS_CHANNEL_ID
from utils.msg_utils import Emojis
from utils.shortcuts import no_ping


# Generic error messages
missing_argument = "Не указан обязательный аргумент"
missing_argument_addition = (". Рекомендую использовать команду в слэш виде "
                    		 "({}) что бы ознакомиться со всеми ее параметрами")
unknown_error = ("Произошла непредвиденная ошибка, пожалуйста, сообщите о ней "
                 "<@536441049644793858> или <@567014541507035148>. Ошибка:\n`{}`")

async def handle_errors(
		ctx: commands.Context | discord.Interaction,
		error: Exception,
		errors: list
	):

	async def send(msg):
		emoji = Emojis.exclamation_mark if not msg.startswith("<") else ''
		if isinstance(ctx, discord.Interaction):
			await ctx.response.send_message(f"{emoji}{msg}", allowed_mentions=no_ping, ephemeral=True)
		else:
			await ctx.reply(f"{emoji}{msg}", allowed_mentions=no_ping, delete_after=(None if ctx.channel.id == \
				BOT_COMMANDS_CHANNEL_ID else 5))

	error_msg = str(error)

	for case in errors:
		case_cost = len(case) - 1
		curr_score = 0
		if "exception" in case and isinstance(error, case["exception"]):
			curr_score += 1
		if "contains" in case and case["contains"] in error_msg:
			curr_score += 1

		if curr_score >= case_cost:
			await send(case["msg"])
			break

	else:
		# Common errors
		if type(error) in (commands.MissingRequiredAttachment, commands.MissingRequiredArgument):
			command_mention = [cmd.mention for cmd in await ctx.bot.tree.fetch_commands() if cmd.name == ctx.command.name]
			message = missing_argument
			if command_mention:
				message += missing_argument_addition.format(command_mention[0])
			await send(message)
		elif isinstance(error, commands.MissingPermissions):
			await send("Недостаточно прав")
		else:
			await send(unknown_error.format(error))
			print(error_msg)
			print(traceback.format_exc())

def totag(id):
	tag = discord.ForumTag(name="manually created ForumTag")
	tag.id = id
	return tag

def is_moderator(user: discord.Member):
	return user.guild_permissions.manage_messages

async def get_help_thread_author(ctx: discord.Interaction | discord.Message):
	starter_msg = await ctx.channel.fetch_message(ctx.channel.id)
	return await ctx.guild.getfetch_member(int(starter_msg.components[0].content.split(">")[0].split("@")[-1]))
