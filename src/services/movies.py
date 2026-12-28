from typing import Awaitable, Callable, Sequence

from sqlalchemy.ext.asyncio import AsyncSession


async def get_items_and_missing_ids(
    db: AsyncSession,
    item_ids: list[int],
    get_all_items_by_ids_list: Callable[[AsyncSession, list[int]], Awaitable[Sequence]],
) -> tuple:
    item_ids_set = set(item_ids)
    items = await get_all_items_by_ids_list(db, list(item_ids_set))
    found_item_ids_set = {item.id for item in items}
    missing_item_ids_list = sorted(item_ids_set - found_item_ids_set)

    return items, missing_item_ids_list
