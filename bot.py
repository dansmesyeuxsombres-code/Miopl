import asyncio
import re
import time
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, BaseFilter
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# ###########################
# !! ЗАМЕНИ ЭТИ 5 СТРОК НА СВОИ ДАННЫЕ !!
# ###########################
BOT_TOKEN = "8876757574:AAEWY1X7qBmD_7fEiLibbxbsLilHbuC4ofw"
ADMIN_CHAT_ID = -1004128189343
CHANNEL_ID = "@veridianlight"
CHANNEL_LINK = "https://t.me/veridianlight"
# ###########################

user_topics = {}
last_message_time = {}
muted_users = {}

SPAM_TIMEOUT = 2

dp = Dispatcher()

# --- Клавиатура подписки ---
def sub_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Подписаться на канал", url=CHANNEL_LINK)],
        [InlineKeyboardButton(text="Проверить подписку", callback_data="check_sub")]
    ])

# --- Проверка подписки ---
async def check_sub(user_id, bot):
    try:
        chat_member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return chat_member.status in ["member", "administrator", "creator"]
    except:
        return False

# --- Фильтр подписанных ---
class SubFilter(BaseFilter):
    async def __call__(self, message: types.Message):
        return await check_sub(message.from_user.id, message.bot)

# --- Извлечение ID пользователя ---
def extract_user_id(text):
    if not text:
        return None
    match = re.search(r"ID:</b> <code>(\d+)</code>", text)
    return int(match.group(1)) if match else None

# --- Получить или создать тему ---
async def get_or_create_topic(user_id: int, user_name: str, bot: Bot) -> int:
    if user_id in user_topics:
        return user_topics[user_id]

    topic = await bot.create_forum_topic(
        chat_id=ADMIN_CHAT_ID,
        name=f"{user_name} (ID:{user_id})"
    )
    topic_id = topic.message_thread_id
    user_topics[user_id] = topic_id

    await bot.send_message(
        chat_id=ADMIN_CHAT_ID,
        message_thread_id=topic_id,
        text=f"Новая тема\nПользователь: {user_name}\nID: <code>{user_id}</code>",
        parse_mode="HTML"
    )
    return topic_id

# ==================== ОБРАБОТЧИКИ ====================

# --- Кнопка "Проверить подписку" ---
@dp.callback_query(F.data == "check_sub")
async def check_callback(callback: types.CallbackQuery):
    if await check_sub(callback.from_user.id, callback.bot):
        await callback.message.edit_text("Готово. Теперь вы можете задать свой вопрос.", reply_markup=None)
        await callback.answer("Подписка подтверждена.")
    else:
        await callback.answer("Вы ещё не подписались на канал.", show_alert=True)

# --- /start ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if await check_sub(message.from_user.id, message.bot):
        await message.answer("Добрый день. Это служба поддержки. Опишите ваш вопрос, и мы постараемся помочь.")
    else:
        await message.answer(
            "Здравствуйте. Для того чтобы написать нам, необходимо подписаться на наш канал:",
            reply_markup=sub_keyboard()
        )

# --- Сообщения от подписанных ---
@dp.message(SubFilter())
async def user_msg(message: types.Message):
    if str(message.chat.id).startswith("-100"):
        return

    user = message.from_user
    now = time.time()

    # Мут
    if user.id in muted_users:
        if now < muted_users[user.id]:
            await message.answer("Вы временно ограничены в отправке сообщений. Пожалуйста, подождите.")
            return
        else:
            del muted_users[user.id]

    # Антиспам
    if user.id in last_message_time:
        if now - last_message_time[user.id] < SPAM_TIMEOUT:
            await message.answer("Пожалуйста, не отправляйте сообщения так часто.")
            return
    last_message_time[user.id] = now

    user_name = user.full_name or user.username or "Без имени"
    topic_id = await get_or_create_topic(user.id, user_name, message.bot)

    caption = (
        f"<b>{user.full_name}</b>\n"
        f"Username: @{user.username or 'нет'}\n"
        f"ID: <code>{user.id}</code>\n"
        f"-----------------------------\n"
    )
    if message.text:
        caption += message.text
    elif message.caption:
        caption += message.caption
    else:
        caption += "[Вложение без описания]"

    if message.photo:
        await message.bot.send_photo(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            photo=message.photo[-1].file_id, caption=caption, parse_mode="HTML"
        )
    elif message.video:
        await message.bot.send_video(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            video=message.video.file_id, caption=caption, parse_mode="HTML"
        )
    elif message.document:
        await message.bot.send_document(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            document=message.document.file_id, caption=caption, parse_mode="HTML"
        )
    elif message.voice:
        await message.bot.send_voice(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            voice=message.voice.file_id, caption=caption, parse_mode="HTML"
        )
    elif message.video_note:
        await message.bot.send_video_note(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            video_note=message.video_note.file_id
        )
        await message.bot.send_message(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            text=caption, parse_mode="HTML"
        )
    else:
        await message.bot.send_message(
            chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id,
            text=caption, parse_mode="HTML"
        )

    await message.answer("Ваше сообщение передано. Мы ответим вам в ближайшее время.")

# --- Неподписанные ---
@dp.message()
async def no_sub(message: types.Message):
    if str(message.chat.id).startswith("-100"):
        return
    await message.answer(
        "Бот недоступен. Пожалуйста, подпишитесь на канал:",
        reply_markup=sub_keyboard()
    )

# --- Ответ админа ---
@dp.message()
async def admin_reply(message: types.Message):
    if not str(message.chat.id).startswith("-100"):
        return
    if not message.reply_to_message:
        return

    replied_text = message.reply_to_message.text or message.reply_to_message.caption or ""
    user_id = extract_user_id(replied_text)

    if not user_id:
        await message.reply("Не удалось определить ID пользователя.")
        return

    try:
        if message.photo:
            await message.bot.send_photo(
                chat_id=user_id,
                photo=message.photo[-1].file_id,
                caption=f"Ответ поддержки:\n{message.caption or ''}",
                parse_mode="HTML"
            )
        elif message.video:
            await message.bot.send_video(
                chat_id=user_id,
                video=message.video.file_id,
                caption=f"Ответ поддержки:\n{message.caption or ''}",
                parse_mode="HTML"
            )
        elif message.document:
            await message.bot.send_document(
                chat_id=user_id,
                document=message.document.file_id,
                caption=f"Ответ поддержки:\n{message.caption or ''}",
                parse_mode="HTML"
            )
        else:
            await message.bot.send_message(
                chat_id=user_id,
                text=f"Ответ поддержки:\n{message.text}",
                parse_mode="HTML"
            )
        await message.reply("Ответ отправлен.")
    except Exception as e:
        await message.reply(f"Ошибка при отправке: {e}")

# --- /ban ---
@dp.message(Command("ban"))
async def ban_user(message: types.Message):
    if not str(message.chat.id).startswith("-100"):
        return

    topic_id = message.message_thread_id
    user_id = None
    for uid, tid in user_topics.items():
        if tid == topic_id:
            user_id = uid
            break

    if not user_id:
        await message.reply("Не удалось определить пользователя.")
        return

    try:
        await message.bot.ban_chat_member(chat_id=user_id, user_id=user_id)
        await message.bot.close_forum_topic(chat_id=ADMIN_CHAT_ID, message_thread_id=topic_id)
        if user_id in user_topics:
            del user_topics[user_id]
        await message.reply(f"Пользователь <code>{user_id}</code> заблокирован. Тема закрыта.", parse_mode="HTML")
    except Exception as e:
        await message.reply(f"Ошибка: {e}")

# --- /unban ---
@dp.message(Command("unban"))
async def unban_user(message: types.Message):
    if not str(message.chat.id).startswith("-100"):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply("Укажите ID: /unban 123456789")
        return

    try:
        user_id = int(args[1])
        await message.bot.unban_chat_member(chat_id=user_id, user_id=user_id)
        await message.reply(f"Пользователь <code>{user_id}</code> разблокирован.", parse_mode="HTML")
    except Exception as e:
        await message.reply(f"Ошибка: {e}")

# --- /mute ---
@dp.message(Command("mute"))
async def mute_user(message: types.Message):
    if not str(message.chat.id).startswith("-100"):
        return

    topic_id = message.message_thread_id
    user_id = None
    for uid, tid in user_topics.items():
        if tid == topic_id:
            user_id = uid
            break

    if not user_id:
        await message.reply("Не удалось определить пользователя.")
        return

    args = message.text.split()
    minutes = 60
    if len(args) >= 2:
        try:
            minutes = int(args[1])
        except:
            pass

    muted_users[user_id] = time.time() + (minutes * 60)
    await message.reply(f"Пользователь <code>{user_id}</code> ограничен на {minutes} мин.", parse_mode="HTML")

# --- /unmute ---
@dp.message(Command("unmute"))
async def unmute_user(message: types.Message):
    if not str(message.chat.id).startswith("-100"):
        return

    topic_id = message.message_thread_id
    user_id = None
    for uid, tid in user_topics.items():
        if tid == topic_id:
            user_id = uid
            break

    if not user_id:
        await message.reply("Не удалось определить пользователя.")
        return

    if user_id in muted_users:
        del muted_users[user_id]
    await message.reply(f"Ограничения с пользователя <code>{user_id}</code> сняты.", parse_mode="HTML")

# ==================== ЗАПУСК ====================
async def main():
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
