from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def kb_start() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Загрузить фото 📸", callback_data="upload_photo")],
        ]
    )

def kb_subscribe(channel_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Подписаться на канал", url=f"https://t.me/{channel_username.lstrip('@')}")],
            [InlineKeyboardButton(text="Проверить подписку ✅", callback_data="check_sub")],
        ]
    )