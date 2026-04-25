"""
Нумерологический Telegram-бот для Марины Смирновой
"""

import logging
import os
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from numerology import (
    life_path_number,
    money_block_number,
    relations_block_number,
    health_block_number,
    personal_year,
    MONEY_BLOCKS,
    RELATIONS_BLOCKS,
    HEALTH_BLOCKS,
    PERSONAL_YEAR_TEXTS,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Состояния диалога
ASK_NAME, ASK_BIRTHDATE, CHOOSE_SPHERE = range(3)

# Ключи для хранения данных пользователя
KEY_NAME = "name"
KEY_BIRTHDATE = "birthdate"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Приветствие и запрос имени."""
    context.user_data.clear()

    text = (
        "Привет! 🌙\n\n"
        "Меня зовут Марина, я нумеролог.\n\n"
        "Я помогаю людям понять, почему в какой-то сфере жизни "
        "всё никак не складывается — и что с этим делать. "
        "Ответ всегда спрятан в дате твоего рождения.\n\n"
        "Давай начнём? Как тебя зовут?"
    )

    await update.message.reply_text(text)
    return ASK_NAME


async def ask_birthdate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Сохраняем имя, просим дату рождения."""
    name = update.message.text.strip()
    context.user_data[KEY_NAME] = name

    await update.message.reply_text(
        f"Очень приятно, {name}! ✨\n\n"
        "Теперь напиши свою дату рождения в формате ДД.ММ.ГГГГ\n"
        "Например: 15.03.1990"
    )
    return ASK_BIRTHDATE


async def choose_sphere(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Разбираем дату рождения, показываем выбор сферы."""
    raw = update.message.text.strip()
    name = context.user_data.get(KEY_NAME, "")

    try:
        birthdate = datetime.strptime(raw, "%d.%m.%Y").date()
    except ValueError:
        await update.message.reply_text(
            "Не могу разобрать дату. Пожалуйста, напиши в формате ДД.ММ.ГГГГ\n"
            "Например: 15.03.1990"
        )
        return ASK_BIRTHDATE

    context.user_data[KEY_BIRTHDATE] = birthdate

    keyboard = [
        [
            InlineKeyboardButton("💰 Деньги", callback_data="money"),
            InlineKeyboardButton("❤️ Отношения", callback_data="relations"),
            InlineKeyboardButton("🌿 Здоровье", callback_data="health"),
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Отлично, {name}! Твоя дата принята 🗓\n\n"
        "Выбери сферу, которая тебя больше всего беспокоит прямо сейчас:",
        reply_markup=reply_markup,
    )
    return CHOOSE_SPHERE


async def show_result(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Показываем блокировку, подарок и CTA."""
    query = update.callback_query
    await query.answer()

    sphere = query.data
    birthdate = context.user_data.get(KEY_BIRTHDATE)
    name = context.user_data.get(KEY_NAME, "")

    if not birthdate:
        await query.edit_message_text("Что-то пошло не так. Напиши /start, чтобы начать заново.")
        return ConversationHandler.END

    # Определяем нужное число и текст блокировки
    if sphere == "money":
        num = money_block_number(birthdate)
        block_text = MONEY_BLOCKS.get(num, MONEY_BLOCKS[1])
        sphere_label = "деньгах"
    elif sphere == "relations":
        num = relations_block_number(birthdate)
        block_text = RELATIONS_BLOCKS.get(num, RELATIONS_BLOCKS[1])
        sphere_label = "отношениях"
    else:  # health
        num = health_block_number(birthdate)
        block_text = HEALTH_BLOCKS.get(num, HEALTH_BLOCKS[1])
        sphere_label = "здоровье"

    # Личный год
    py_num = personal_year(birthdate, 2026)
    py_text = PERSONAL_YEAR_TEXTS.get(py_num, PERSONAL_YEAR_TEXTS[1])

    # Число судьбы для контекста
    lp = life_path_number(birthdate)

    # Сообщение 1: блокировка
    intro = (
        f"{name}, твоё число судьбы — *{lp}*\n\n"
        f"Вот что нумерология говорит о твоей блокировке в {sphere_label}:\n\n"
    )
    await query.edit_message_text(
        intro + block_text,
        parse_mode="Markdown",
    )

    # Сообщение 2: подарок — личный год
    gift_text = (
        "🎁 *А вот твой подарок!*\n\n"
        f"Давай посмотрим, какой личный год ты проживаешь в 2026-м:\n\n"
        + py_text
    )
    await query.message.reply_text(gift_text, parse_mode="Markdown")

    # Сообщение 3: CTA
    cta_keyboard = [
        [
            InlineKeyboardButton(
                "📖 Получить разбор за 990 ₽",
                url="https://t.me/smirnovamarina_n",
            )
        ]
    ]
    cta_markup = InlineKeyboardMarkup(cta_keyboard)

    cta_text = (
        "✨ *Хочешь узнать всё?*\n\n"
        "Это был лишь небольшой фрагмент твоей нумерологической карты.\n\n"
        "В полном разборе ты получишь:\n"
        "• Все числа твоей карты и что они означают\n"
        "• Твои сильные стороны и точки роста\n"
        "• Конкретные рекомендации по каждой сфере жизни\n"
        "• Прогноз на ближайший год\n\n"
        "💥 *Только сейчас — 990 ₽ вместо 5 000 ₽*\n\n"
        "Нажми кнопку и напиши мне в личные сообщения 👇"
    )

    await query.message.reply_text(
        cta_text,
        parse_mode="Markdown",
        reply_markup=cta_markup,
    )

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отмена диалога."""
    await update.message.reply_text(
        "Диалог прерван. Напиши /start, чтобы начать заново."
    )
    return ConversationHandler.END


def main() -> None:
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("Переменная окружения BOT_TOKEN не задана!")

    application = Application.builder().token(token).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_birthdate)
            ],
            ASK_BIRTHDATE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, choose_sphere)
            ],
            CHOOSE_SPHERE: [
                CallbackQueryHandler(show_result, pattern="^(money|relations|health)$")
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    application.add_handler(conv_handler)

    logger.info("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
