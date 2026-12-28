from settings import DMS_LOGS_GUILD_ID

from utils.database import mongo_client

users_collection = mongo_client.users


class DB:
	class DMs:
		async def get_channel(user_id, bot):
			user_doc = await users_collection.find_one({"_id": user_id})
			if not user_doc:
				await DB.add_user(user_id, bot)
				user_doc = await users_collection.find_one({"_id": user_id})
			assert user_doc
			return await bot.getfetch_channel(user_doc["dms_channel_id"])

	async def add_user(id, bot):
		id = int(id)
		# Check if user already exists in the database
		if await users_collection.find_one({"_id": id}):
			return

		# Creating dms channel
		user = await bot.getfetch_user(id)
		dms_log_guild = await bot.fetch_guild(DMS_LOGS_GUILD_ID)
		dms_log_channel = await dms_log_guild.create_text_channel(user.name, topic=str(id))

		# Adding user into db
		user_doc = {
			"_id": id,
			"dms_channel_id": dms_log_channel.id,
			"disapproved_ga": 0,
			"last_disapproved_ga": 0
		}
		await users_collection.insert_one(user_doc)
