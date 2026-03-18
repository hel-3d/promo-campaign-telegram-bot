from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from app.config import load_config
from app.db import Database
from app.keyboards import kb_start, kb_subscribe
from app.gpt_verify import verify_photo_with_gpt_stub
from app.promo import load_codes_from_file, pick_tier_with_available
from aiogram.types import FSInputFile

DATA_DIR = Path("./data")
TEMPLATES_DIR = DATA_DIR / "templates"

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

class Flow(StatesGroup):
    waiting_photo = State()

async def ensure_promo_codes_loaded(db: Database, cfg) -> None:
    # Загружаем коды из файлов (если таблица пустая)
    if await db.promo_exists():
        return

    files = {
        10: Path(cfg.codes_10_path),
        15: Path(cfg.codes_15_path),
        20: Path(cfg.codes_20_path),
    }

    for tier, path in files.items():
        codes = load_codes_from_file(str(path))
        if codes:
            await db.bulk_add_promo_codes(codes, tier)

async def check_user_subscribed(bot: Bot, channel_username: str, user_id: int) -> bool:
    """
    Требует, чтобы бот был админом канала (или имел права смотреть участников).
    """
    member = await bot.get_chat_member(chat_id=channel_username, user_id=user_id)
    return member.status in ("creator", "administrator", "member")

async def send_gift(bot: Bot, chat_id: int, tier: int, promo_code: str) -> None:
    """
    Отправляет картинку-макет + текст с промокодом.
    Если файлов макетов нет — просто текст.
    """
    template_map = {
        10: TEMPLATES_DIR / "gift_10.png",
        15: TEMPLATES_DIR / "gift_15.png",
        20: TEMPLATES_DIR / "gift_20.png",
    }
    p = template_map[tier]

    text = (
        f"Твой весенний подарок от O’STIN 🌸\n\n"
        f"Твой промокод: **{promo_code}**\n\n"
    )

    if p.exists():
        await bot.send_photo(
            chat_id=chat_id,
            photo=FSInputFile(str(p)),
            caption=text,
            parse_mode="Markdown",
        )
    else:
        await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")

async def main() -> None:
    cfg = load_config()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

    bot = Bot(token=cfg.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    db = Database(cfg.database_path)
    await db.connect()
    await ensure_promo_codes_loaded(db, cfg)

    @dp.message(CommandStart())
    async def start_cmd(msg: Message, state: FSMContext) -> None:
        await db.upsert_user_start(msg.from_user.id, now_iso())
        await state.clear()

        text = (
            "Привет! 🌸\n"
            "Зарядись весенним настроением с O’STIN.\n\n"
            "Сделай фото на нашей фотозоне, загрузи его и получи персональный подарок.\n\n"
            "Нажми кнопку ниже, чтобы начать."
        )
        await msg.answer(text, reply_markup=kb_start())

    @dp.callback_query(F.data == "upload_photo")
    async def upload_photo_cb(cb: CallbackQuery, state: FSMContext) -> None:
        await cb.answer()
        await state.set_state(Flow.waiting_photo)
        await cb.message.answer("Загрузи фото с фотозоны 📸")

    @dp.message(Flow.waiting_photo, F.photo)
    async def got_photo(msg: Message, state: FSMContext) -> None:
        photo = msg.photo[-1]
        file = await msg.bot.get_file(photo.file_id)
        file_bytes = await msg.bot.download_file(file.file_path)

        verify = await verify_photo_with_gpt_stub(file_bytes.read())
        await db.save_photo(msg.from_user.id, photo.file_id, verify.ok)

        await state.clear()

        if not verify.ok:
            await msg.answer(
                "Похоже, это не фото с нашей фотозоны 😔\n"
                "Попробуй сделать фото так, чтобы фотозона/стойка была хорошо видна, и отправь ещё раз.\n\n"
                "Нажми «Загрузить фото 📸».",
                reply_markup=kb_start(),
            )
            return

        await msg.answer(
            "Отличное фото! 💫\n"
            "Теперь подпишись на наш Telegram-канал, чтобы получить подарок.",
            reply_markup=kb_subscribe(cfg.channel_username),
        )

    @dp.message(Flow.waiting_photo)
    async def waiting_photo_wrong_content(msg: Message) -> None:
        await msg.answer("Пожалуйста, отправь именно фото 📸")

    @dp.callback_query(F.data == "check_sub")
    async def check_sub_cb(cb: CallbackQuery) -> None:
        await cb.answer()

        user_id = cb.from_user.id
        photo_ok, _, promo = await db.get_user_flags(user_id)

        if promo:
            await cb.message.answer("Промокод уже выдан ✅ Отправляю его повторно:")
            # если не знаем tier — просто текстом (100% надёжно)
            await cb.message.answer(f"Твой промокод: {promo}")
            return

        if not photo_ok:
            await cb.message.answer("Сначала загрузи фото с фотозоны 📸", reply_markup=kb_start())
            return

        try:
            is_sub = await check_user_subscribed(cb.bot, cfg.channel_username, user_id)
        except Exception:
            await cb.message.answer(
                "Не получилось проверить подписку автоматически.\n"
                "Скорее всего, боту нужны права администратора в канале.\n\n"
                "Пожалуйста, подпишись на канал и нажми «Проверить подписку ✅» ещё раз."
            )
            return

        await db.set_subscribed(user_id, is_sub)

        if not is_sub:
            await cb.message.answer(
                "Ты пока не подписался 🙌\n"
                "Подпишись на канал и нажми «Проверить подписку ✅»",
                reply_markup=kb_subscribe(cfg.channel_username),
            )
            return

        available = {
            10: await db.count_unused(10),
            15: await db.count_unused(15),
            20: await db.count_unused(20),
        }
        tier = pick_tier_with_available(available)
        if tier is None:
            await cb.message.answer(
                "Упс — промокоды закончились 😔\n"
                "Пожалуйста, обратись к промо-персоналу на площадке."
            )
            return

        code = await db.give_next_promo_code(user_id, tier, now_iso())
        if not code:
            await cb.message.answer(
                "Упс — промокоды закончились 😔\n"
                "Пожалуйста, обратись к промо-персоналу на площадке."
            )
            return

        await cb.message.answer("Спасибо за подписку! 🎉")
        await send_gift(cb.bot, cb.message.chat.id, tier, code)

    try:
        await dp.start_polling(bot)
    finally:
        await db.close()

if __name__ == "__main__":
    asyncio.run(main())