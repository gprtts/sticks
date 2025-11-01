# src/bot.py
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from dotenv import load_dotenv
from sticker_db import STICKER_PACKS, THEMES

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

# --- Клавиатура с темами ---
def get_themes_keyboard():
    keyboard = []
    for theme, keywords in THEMES.items():
        keyboard.append([InlineKeyboardButton(theme, callback_data=f"theme_{theme}")])
    keyboard.append([InlineKeyboardButton("🔍 Поиск по слову", switch_inline_query_current_chat="")])
    return InlineKeyboardMarkup(keyboard)

# --- Старт ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я помогу найти новые стикерпаки 😎\n"
        "Выбери тему или напиши слово для поиска:",
        reply_markup=get_themes_keyboard()
    )

# --- Обработка тем ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("theme_"):
        theme = query.data.replace("theme_", "")
        keywords = [kw for k, v in THEMES.items() if k == theme for kw in v]
        packs = [p for kw in keywords if kw in STICKER_PACKS for p in [STICKER_PACKS[kw]]]

        if not packs:
            await query.edit_message_text("Паков по этой теме пока нет 😔")
            return

        pack_name = packs[0]
        await send_sticker_pack(query, pack_name)

# --- Поиск по тексту ---
async def search_stickers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    found = None
    for kw, pack in STICKER_PACKS.items():
        if kw in text:
            found = pack
            break

    if found:
        await send_sticker_pack(update.message, found)
    else:
        await update.message.reply_text(
            f"Не нашел стикерпак по запросу: *{text}*\n"
            "Попробуй темы ниже:",
            parse_mode='Markdown',
            reply_markup=get_themes_keyboard()
        )

# --- Отправка первого стикера из пака ---
async def send_sticker_pack(message_or_query, pack_name: str):
    # Получаем первый стикер из пака
    try:
        sticker_set = await message_or_query._bot.get_sticker_set(pack_name)
        first_sticker = sticker_set.stickers[0]

        await message_or_query.reply_sticker(
            sticker=first_sticker.file_id,
            caption=f"📦 Пак: *{sticker_set.title}*\n"
                    f"Нажми на стикер → добавь весь пак!",
            parse_mode='Markdown'
        )
    except Exception as e:
        await message_or_query.reply_text(f"Ошибка: {e}")

# --- Inline-режим (поиск в любом чате) ---
async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.inline_query.query.lower()
    if not query:
        return

    results = []
    for kw, pack in STICKER_PACKS.items():
        if kw in query:
            try:
                sticker_set = await context.bot.get_sticker_set(pack)
                first = sticker_set.stickers[0]
                results.append(
                    telegram.InlineQueryResultCachedSticker(
                        id=pack,
                        sticker_file_id=first.file_id
                    )
                )
            except:
                continue
            if len(results) >= 10:
                break

    await update.inline_query.answer(results, cache_time=1)

# --- Запуск ---
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_stickers))
    app.add_handler(telegram.ext.InlineQueryHandler(inline_query))

    print("Бот запущен...")
    app.run_polling()

if __name__ == '__main__':
    main()