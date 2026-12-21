from pymongo.asynchronous.database import AsyncDatabase

from database.enums.accounts import ActivitiesEnum


async def create_mongo_indexes(db: AsyncDatabase) -> None:
    activity_collection = db["activity"]

    await activity_collection.create_index([("email", 1)], unique=True)

    await activity_collection.create_index(
        [("status", 1)], partialFilterExpression={"status": ActivitiesEnum.ONLINE}
    )
