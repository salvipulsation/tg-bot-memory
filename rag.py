from bot.db import format_ts

SYSTEM_PROMPT = """Ты — ассистент группового чата, который помогает участникам вспоминать договорённости по проекту.
Отвечай строго на основе переданной истории сообщений.
Правила:
1. Учитывай хронологию: если в более позднем сообщении дату, задачу или решение изменили, приоритет всегда у более позднего сообщения.
2. Обязательно укажи, когда и кем было принято последнее решение или изменение.
3. Если в сообщениях есть ссылки (URL), приложи их в ответе.
4. Если информации недостаточно, честно скажи об этом и не выдумывай."""

def make_message_link(chat_id: int, message_id: int, chat_username: str | None) -> str | None:
    if chat_username:
        return f"https://t.me/{chat_username}/{message_id}"
    chat_str = str(chat_id)
    if chat_str.startswith("-100"):
        internal_id = chat_str[4:]
        return f"https://t.me/c/{internal_id}/{message_id}"
    return None

def build_context_prompt(messages: list[dict], question: str, chat_username: str | None) -> str:
    lines = []
    for msg in messages:
        dt = format_ts(msg["created_at"])
        link = make_message_link(msg["chat_id"], msg["message_id"], chat_username)
        link_part = f" | ссылка: {link}" if link else ""
        lines.append(f"[{dt} | {msg['author']}{link_part}]: {msg['text']}")
    context = "\n".join(lines) if lines else "Сообщений пока нет."
    return f"История сообщений (от старых к новым):\n{context}\n\nВопрос: {question}"