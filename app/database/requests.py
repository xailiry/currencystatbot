from sqlalchemy.exc import NoResultFound

from app.database.models import async_session
from app.database.models import User, FavoritePair
from sqlalchemy import select, func

from app.utils.logger import logger


async def set_user(tg_id: int) -> None:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id == tg_id))

        if not user:
            logger.debug(f"Регистрация пользователя: {tg_id}")
            session.add(User(tg_id=tg_id))
            await session.commit()


async def get_user_favorites(tg_id: int):
    logger.info(f"Запрос избранных пар пользователя: {tg_id}")
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id == tg_id))
        if not user:
            return []
        else:
            favorite_pairs = await session.scalars(select(FavoritePair).where(FavoritePair.user_id == user.id))
            return favorite_pairs.all()


async def remove_favorite_pair(tg_id: int, pair: str):
    async with async_session() as session:
        logger.info(f"Пользователь {tg_id} пытается удалить пару: {pair}")
        try:
            user = await session.scalar(select(User).where(User.tg_id == tg_id))

            if not user:
                logger.warning(f"Пользователь {tg_id} не найден в БД")
                return 'user_not_found'

            favorite_pair = await session.scalar(
                select(FavoritePair).where(
                    FavoritePair.user_id == user.id,
                    FavoritePair.pair == pair
                )
            )

            if not favorite_pair:
                logger.info(f'У пользователя {tg_id} нет пары {pair} в избранном')
                return 'pair_not_found'

            await session.delete(favorite_pair)
            await session.commit()

            logger.info(f"Пара {pair} удалена у пользователя {tg_id}")
            return 'success'

        except Exception as e:
            logger.error(f"Ошибка при удалении пары {pair} у пользователя {tg_id}: {e}")
            return 'error'


async def add_favorite_pair(tg_id: int, pair: str, max_pairs: int = 12) -> str:
    async with async_session() as session:
        logger.info(f"Пользователь {tg_id} пытается добавить пару: {pair}")

        try:
            user = await session.scalar(select(User).where(User.tg_id == tg_id))

            if not user:
                logger.warning(f"Пользователь {tg_id} не найден в БД")
                return "user_not_found"

            # считаем текущее количество пар
            current_count = await session.scalar(
                select(func.count(FavoritePair.id)).where(FavoritePair.user_id == user.id)
            )

            logger.debug(f"У пользователя {tg_id} текущее количество пар: {current_count}/{max_pairs}")

            if current_count >= max_pairs:
                logger.warning(f"Пользователь {tg_id} достиг лимита пар ({current_count}/{max_pairs})")
                return "limit_reached"

            # чек, есть ли уже такая пара
            existing = await session.scalar(
                select(FavoritePair).where(
                    FavoritePair.user_id == user.id,
                    FavoritePair.pair == pair,
                )
            )

            if existing:
                logger.info(f"Пара {pair} уже есть в избранном у пользователя {tg_id}")
                return "already_exists"

            # добавляем новую пару
            new_favorite_pair = FavoritePair(user_id=user.id, pair=pair)
            session.add(new_favorite_pair)
            await session.commit()

            logger.info(
                f"Пара {pair} успешно добавлена для пользователя {tg_id}. Теперь пар: {current_count + 1}/{max_pairs}")
            return "success"

        except Exception as e:
            logger.error(f"Неизвестная ошибка при добавлении пары {pair} для пользователя {tg_id}: {e}")
            return "error"
