
import asyncio
import time
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import load_config
from bot.db import init_db, set_consent, has_consent, save_message, search_messages, get_recent_messages
from bot.llm import LLMClient
from bot.rag import SYSTEM_PROMPT, build_context_prompt

config = load_config()
conn = init_db(config.db_path)
llm = LLMClient(config.llm_api_key, config.llm_model)

dp = Dispatcher()

@dp.message(Command("start", "help"))
async def cmd_help(message: Message):
    await message.reply(
        "Я бот с памятью группового чата.\n"
        "/consent_on — разрешить сохранять мои сообщения\n"
        "/consent_off — запретить сохранение\n"
        "/ask <вопрос> — найти договорённости по переписке\n"
        "/summary — сводка договорённостей за последние 24 часа"
    )

@dp.message(Command("consent_on"))
async def cmd_consent_on(message: Message):
    if not message.from_user:
        return
    set_consent(conn, message.chat.id, message.from_user.id, True)
    await message.reply("Готово, ваши новые сообщения в этом чате будут сохраняться для поиска.")

@dp.message(Command("consent_off"))
async def cmd_consent_off(message: Message):
    if not message.from_user:
        return
    set_consent(conn, message.chat.id, message.from_user.id, False)
    await message.reply("Ок, ваши новые сообщения больше не сохраняются.")

@dp.message(Command("ask"))
async def cmd_ask(message: Message):
    question = (message.text or "").replace("/ask", "", 1).strip()
    if not question:
        await message.reply("Напишите вопрос после команды, например: /ask Когда показываем проект?")
        return

    found = search_messages(conn, message.chat.id, question, limit=25)
    prompt = build_context_prompt(found, question, message.chat.username)
    answer = llm.answer(SYSTEM_PROMPT, prompt)
    await message.reply(answer)

@dp.message(Command("summary"))
async def cmd_summary(message: Message):
    since_ts = int(time.time()) - 86400
    recent = get_recent_messages(conn, message.chat.id, since_ts)
    if not recent:
        await message.reply("За последние 24 часа сохранённых сообщений нет.")
        return

    prompt = build_context_prompt(
        recent,
        "Сделай краткую сводку: принятые решения, задачи, исполнители и сроки.",
        message.chat.username,
    )
    answer = llm.answer(SYSTEM_PROMPT, prompt)
    await message.reply(answer)

@dp.message(F.text & ~F.text.startswith("/"))
async def handle_group_message(message: Message):
    if message.chat.type not in ("group", "supergroup") or not message.from_user:
        return
    if not has_consent(conn, message.chat.id, message.from_user.id):
        return

    author = message.from_user.username or message.from_user.full_name
    if message.from_user.username:
        author = f"@{author}"

    save_message(
        conn=conn,
        chat_id=message.chat.id,
        message_id=message.message_id,
        user_id=message.from_user.id,
        author=author,
        text=message.text or "",
        created_at=int(message.date.timestamp()),
    )

async def main():
    bot = Bot(token=config.bot_token)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())