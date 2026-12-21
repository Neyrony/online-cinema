import pymongo
from pymongo.asynchronous.database import AsyncDatabase

from database.enums.accounts import ActivitiesEnum
from schemas.accounts.activities import UserActivity
from user_activities.interfaces import UserActivityRepositoryInterface


class UserActivityRepository(UserActivityRepositoryInterface):
    def __init__(self, mongo_db: AsyncDatabase):
        self.db = mongo_db

    async def upsert_user_activity(self, user_data: UserActivity) -> dict | None:
        user_activity = await self.db["activity"].find_one_and_update(
            {"email": user_data.email},
            {"$set": {**user_data.model_dump(exclude_unset=True, exclude_none=True)}},
            upsert=True,
            return_document=pymongo.ReturnDocument.AFTER,
        )

        if user_activity is None:
            return None

        return user_activity

    async def get_all_active_user(self) -> list[dict]:
        return (
            await self.db["activity"]
            .find({"status": ActivitiesEnum.ONLINE}, {"_id": 0})
            .to_list()
        )
