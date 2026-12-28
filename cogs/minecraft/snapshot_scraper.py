from discord.ext import commands, tasks

from aiohttp import ClientSession
from asyncio import sleep

from settings import SNAPSHOT_PING_ROLE, SNAPSHOTS_CHANNEL_ID
from utils import Emojis, mongo_client


db = mongo_client.minecraft_data


class SnapshotScraper(commands.Cog):
	def __init__(self, bot):
		self.bot = bot
		self.check_for_update.start()

	async def cog_unload(self) -> None:
		self.check_for_update.cancel()

	@commands.Cog.listener(name="on_message")
	async def on_version_release(self, msg):
		if "Mojira" in msg.author.name and msg.author.bot and "has been released." in msg.content:
			latest_known_version = (await db.find_one({"_id": "latest_known_snapshot"}))["_"]
			waiting_msg = await msg.reply(f"{Emojis.typing} Найс, жду ченжлог")

			for i in range(6):
				self.check_for_update.restart()
				if (await db.find_one({"_id": "latest_known_snapshot"}))["_"] != latest_known_version:
					break
				await sleep(60)
			await waiting_msg.delete()

	@tasks.loop(minutes=12)
	async def check_for_update(self):
		if self.bot.is_closed():
			return False

		snapshot_channel = await self.bot.getfetch_channel(SNAPSHOTS_CHANNEL_ID)
		last_known_version = (await db.find_one({"_id": "latest_known_snapshot"}))["_"]
		async with ClientSession() as session:
			async with session.get("https://launchermeta.mojang.com/mc/game/version_manifest.json",
				headers={"User-Agent": "AntBot discord bot"}) as response:
				data = await response.json()
		latest_version_id = data["versions"][0]["id"]

		latest_version = latest_version_id\
			.replace(".", "-")\
			.replace("pre", "pre-release")\
			.replace("rc", "release-candidate")

		if latest_version_id != last_known_version:
			await db.update_one({"_id": "latest_known_snapshot"}, {"$set": {"_": latest_version_id}})
			snapshot_msg = await snapshot_channel.send(f"# {latest_version}\n<@&{SNAPSHOT_PING_ROLE}>\nhttps://www.minecraft.net"
				f"/en-us/article/minecraft-{'snapshot-' if latest_version == latest_version_id else ''}"
				f"{'java-edition-' if data['versions'][0]['type'] == 'release' else ''}{latest_version}")
			await snapshot_msg.pin()

	@check_for_update.before_loop
	async def before_check_for_update(self):
		await self.bot.wait_until_ready()
