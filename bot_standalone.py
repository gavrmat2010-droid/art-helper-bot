"""
Art Helper - Telegram Bot (Standalone версия)
Автоматическая выдача 3-дневных триал ключей БЕЗ API
"""

import telebot
from telebot import types
import sqlite3
from datetime import datetime, timedelta
import random
import string
import os
from threading import Thread
from http.server import HTTPServer, BaseHTTPRequestHandler

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "8793895907:AAFklf-iIJf0u9K-YWq9kWpyJM13R2A4Cps"

# ===== ИНИЦИАЛИЗАЦИЯ =====
bot = telebot.TeleBot(BOT_TOKEN)

# База данных для отслеживания выдачи триалов
def init_db():
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            trial_given INTEGER DEFAULT 0,
            trial_key TEXT,
            trial_date TEXT,
            last_interaction TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Проверить, получал ли пользователь триал
def has_trial(user_id):
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    cursor.execute('SELECT trial_given, trial_key FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()

    if result:
        return result[0] == 1, result[1]
    return False, None

# Сохранить пользователя
def save_user(user_id, username, first_name):
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO users (user_id, username, first_name, last_interaction)
        VALUES (?, ?, ?, ?)
    ''', (user_id, username, first_name, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

    # Обновляем last_interaction если пользователь уже есть
    cursor.execute('''
        UPDATE users SET last_interaction = ? WHERE user_id = ?
    ''', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), user_id))

    conn.commit()
    conn.close()

# Выдать триал
def give_trial(user_id, key):
    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE users
        SET trial_given = 1, trial_key = ?, trial_date = ?
        WHERE user_id = ?
    ''', (key, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), user_id))
    conn.commit()
    conn.close()

# Генерация ключа локально (формат: XXXXX-XXXXX-XXXXX-XXXXX)
def generate_trial_key():
    segments = []
    for _ in range(4):
        segment = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))
        segments.append(segment)
    return '-'.join(segments)

# ===== КОМАНДЫ БОТА =====

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username or "NoUsername"
    first_name = message.from_user.first_name or "User"

    # Сохраняем пользователя
    save_user(user_id, username, first_name)

    # Отправляем приветственное сообщение
    try:
        # Проверяем есть ли картинка
        import os
        if os.path.exists('welcome.png'):
            with open('welcome.png', 'rb') as photo:
                markup = types.InlineKeyboardMarkup()
                btn_trial = types.InlineKeyboardButton("🎁 Получить 3 дня бесплатно", callback_data='get_trial')
                btn_help = types.InlineKeyboardButton("❓ Помощь", callback_data='help')
                markup.add(btn_trial)
                markup.add(btn_help)

                welcome_text = (
                    f"🎮 <b>Добро пожаловать, {first_name}!</b>\n\n"
                    f"<b>Art Helper</b> — твой юридический помощник для AmazingRP\n\n"
                    f"📋 <b>Что я умею:</b>\n"
                    f"• Офицерам: помогаю с задержаниями, статьями, процедурами\n"
                    f"• Криминалу: объясняю права, сроки, законность ареста\n\n"
                    f"🎁 Получи <b>3 дня бесплатно</b> прямо сейчас!"
                )

                bot.send_photo(
                    message.chat.id,
                    photo,
                    caption=welcome_text,
                    parse_mode='HTML',
                    reply_markup=markup
                )
        else:
            raise FileNotFoundError
    except FileNotFoundError:
        # Если картинки нет - отправляем текстом
        markup = types.InlineKeyboardMarkup()
        btn_trial = types.InlineKeyboardButton("🎁 Получить 3 дня бесплатно", callback_data='get_trial')
        btn_help = types.InlineKeyboardButton("❓ Помощь", callback_data='help')
        markup.add(btn_trial)
        markup.add(btn_help)

        welcome_text = (
            f"🎮 <b>Добро пожаловать, {first_name}!</b>\n\n"
            f"<b>Art Helper</b> — твой юридический помощник для AmazingRP\n\n"
            f"📋 <b>Что я умею:</b>\n"
            f"• Офицерам: помогаю с задержаниями, статьями, процедурами\n"
            f"• Криминалу: объясняю права, сроки, законность ареста\n\n"
            f"🎁 Получи <b>3 дня бесплатно</b> прямо сейчас!"
        )

        bot.send_message(
            message.chat.id,
            welcome_text,
            parse_mode='HTML',
            reply_markup=markup
        )

@bot.message_handler(commands=['help'])
def help_command(message):
    help_text = (
        "📖 <b>Помощь по боту Art Helper</b>\n\n"
        "<b>Команды:</b>\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать эту справку\n"
        "/key - Проверить свой ключ\n"
        "/info - Информация о Art Helper\n\n"
        "<b>Как получить триал:</b>\n"
        "1. Нажми кнопку '🎁 Получить 3 дня бесплатно'\n"
        "2. Получишь ключ активации\n"
        "3. Введи ключ в программе Art Helper\n\n"
        "⚠️ Триал выдаётся <b>один раз</b> на пользователя!"
    )

    bot.send_message(message.chat.id, help_text, parse_mode='HTML')

@bot.message_handler(commands=['key'])
def check_key(message):
    user_id = message.from_user.id
    has_key, key = has_trial(user_id)

    if has_key:
        bot.send_message(
            message.chat.id,
            f"🔑 <b>Твой ключ:</b>\n\n<code>{key}</code>\n\n"
            f"📋 Скопируй его и введи в программе Art Helper",
            parse_mode='HTML'
        )
    else:
        bot.send_message(
            message.chat.id,
            "❌ У тебя ещё нет ключа.\n\n"
            "Нажми /start и получи 3 дня бесплатно!",
            parse_mode='HTML'
        )

@bot.message_handler(commands=['info'])
def info(message):
    info_text = (
        "ℹ️ <b>О программе Art Helper</b>\n\n"
        "<b>Art Helper</b> — юридический помощник для игры AmazingRP\n\n"
        "🎯 <b>Возможности:</b>\n"
        "• Поиск по законам (УК, КоАП, ФЗОП)\n"
        "• База всех 12 серверов AmazingRP\n"
        "• Разделы: Офицер и Крайм\n"
        "• Быстрый поиск статей\n"
        "• Просмотр наказаний\n\n"
        "🎁 <b>Триал:</b> 3 дня бесплатно\n"
        "💰 <b>Полная версия:</b> Напиши /start\n\n"
        "📞 <b>Поддержка:</b> @art_helper_support"
    )

    bot.send_message(message.chat.id, info_text, parse_mode='HTML')

# ===== ОБРАБОТКА КНОПОК =====

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id

    if call.data == 'get_trial':
        # Проверяем, не получал ли уже триал
        has_key, existing_key = has_trial(user_id)

        if has_key:
            bot.answer_callback_query(
                call.id,
                "❌ Ты уже получал триал!",
                show_alert=True
            )
            bot.send_message(
                call.message.chat.id,
                f"🔑 <b>Твой ключ:</b>\n\n<code>{existing_key}</code>\n\n"
                f"📋 Используй команду /key чтобы посмотреть его снова",
                parse_mode='HTML'
            )
            return

        # Генерируем новый ключ
        bot.answer_callback_query(call.id, "⏳ Генерирую ключ...")

        trial_key = generate_trial_key()

        # Сохраняем в базу
        give_trial(user_id, trial_key)

        # Отправляем ключ
        success_text = (
            "✅ <b>Триал ключ успешно сгенерирован!</b>\n\n"
            f"🔑 <b>Твой ключ:</b>\n<code>{trial_key}</code>\n\n"
            f"📋 <b>Как активировать:</b>\n"
            f"1. Скачай Art Helper\n"
            f"2. Запусти программу\n"
            f"3. Введи этот ключ\n\n"
            f"⏰ <b>Срок действия:</b> 3 дня\n\n"
            f"💡 <b>Команда /key</b> покажет твой ключ в любое время"
        )

        bot.send_message(call.message.chat.id, success_text, parse_mode='HTML')

    elif call.data == 'help':
        help_command(call.message)

# ===== АДМИН КОМАНДЫ =====

ADMIN_IDS = [123456789]  # ЗАМЕНИ НА СВОЙ TELEGRAM ID (узнай у @userinfobot)

@bot.message_handler(commands=['stats'])
def stats(message):
    if message.from_user.id not in ADMIN_IDS:
        bot.send_message(message.chat.id, "❌ У тебя нет доступа к этой команде")
        return

    conn = sqlite3.connect('bot_users.db')
    cursor = conn.cursor()

    total_users = cursor.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    trials_given = cursor.execute('SELECT COUNT(*) FROM users WHERE trial_given = 1').fetchone()[0]

    conn.close()

    stats_text = (
        f"📊 <b>Статистика бота</b>\n\n"
        f"👥 Всего пользователей: {total_users}\n"
        f"🎁 Триалов выдано: {trials_given}\n"
        f"📈 Конверсия: {round(trials_given / total_users * 100, 1) if total_users > 0 else 0}%"
    )

    bot.send_message(message.chat.id, stats_text, parse_mode='HTML')

# ===== ЗАПУСК БОТА =====

# Простой HTTP сервер для Render.com
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Bot is running!')

    def log_message(self, format, *args):
        pass  # Отключаем логи HTTP

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    print(f"Web server running on port {port}")
    server.serve_forever()

if __name__ == '__main__':
    # Устанавливаем UTF-8 для Windows
    import sys
    if sys.platform == 'win32':
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

    print("=" * 50)
    print("Art Helper Bot zapushchen!")
    print(f"Vremya: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Bot: @Art_Helper_Amazing_Bot")
    print("=" * 50)
    print("Bot rabotaet... (Ctrl+C dlya ostanovki)")

    # Запускаем веб-сервер в отдельном потоке (для Render.com)
    web_thread = Thread(target=run_web_server, daemon=True)
    web_thread.start()

    try:
        bot.infinity_polling()
    except KeyboardInterrupt:
        print("\nBot ostanovlen")
