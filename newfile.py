# bot.py
import telebot
from datetime import datetime, timedelta
import json
import os

TOKEN = "8593709675:AAHWKxzj8Z_Bfl8FeEW4Phlr5nSblJnSaks"
bot = telebot.TeleBot(TOKEN, parse_mode='HTML')

# Удаляем webhook, чтобы не было ошибки 409
bot.remove_webhook()

RULES_FILE = "rules.json"
STICKERS_FILE = "stickers.json"
TOPS_FILE = "tops.json"

# ================== ХРАНИЛИЩЕ ==================
def load_json(filename, default):
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(filename, data):
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except:
        pass

RULES = load_json(RULES_FILE, {})
STICKER_LOCK = load_json(STICKERS_FILE, {})
TOPS = load_json(TOPS_FILE, {})

def save_rules():
    save_json(RULES_FILE, RULES)

def save_stickers():
    save_json(STICKERS_FILE, STICKER_LOCK)

def save_tops():
    save_json(TOPS_FILE, TOPS)

# ================== НАСТРОЙКИ ==================
WORD_FILTER = {
    "хуй","хуи","хуя","хуе","хуё","пизд","пiзд","еба","ебу","ёб","еби","ебл",
    "бля","бляд","сука","сучк","мраз","гандон","даун","дебил","мудак","шлюх",
    "проститут","чмо","урод","падла","мразь","твар","нахер","нахуй","похер"
}

ALLOWED_REASONS = {
    'мат':'мат','оскорбление':'оскорбление','флуд':'флуд','пиар':'пиар','реклама':'реклама'
}

def is_chat_mod(user_id, chat_id):
    try:
        admins = bot.get_chat_administrators(chat_id)
        for a in admins:
            if a.user.id == user_id:
                return True
    except:
        pass
    return False

def parse_time(text):
    if not text or len(text) < 2:
        return None
    try:
        num = int(text[:-1])
    except:
        return None
    unit = text[-1].lower()
    if unit == 'm':
        return timedelta(minutes=num)
    if unit == 'h':
        return timedelta(hours=num)
    if unit == 'd':
        return timedelta(days=num)
    return None

def human_duration(text):
    if not text or len(text) < 2:
        return text
    try:
        num = int(text[:-1])
    except:
        return text
    unit = text[-1].lower()
    if unit == 'm':
        return f"{num} минут"
    if unit == 'h':
        if 11 <= num % 100 <= 14:
            suf = "часов"
        elif num % 10 == 1:
            suf = "час"
        elif 2 <= num % 10 <= 4:
            suf = "часа"
        else:
            suf = "часов"
        return f"{num} {suf}"
    if unit == 'd':
        if num == 1:
            return "1 день"
        return f"{num} дней"
    return text

def get_username_display(u):
    if getattr(u, "username", None):
        return f"@{u.username}"
    return f"id{u.id}"

# ================= МУТЫ =================
@bot.message_handler(commands=['mute'])
def cmd_mute(message):
    if not is_chat_mod(message.from_user.id, message.chat.id):
        return
    if not message.reply_to_message:
        return
    parts = message.text.split()
    duration_arg = parts[1] if len(parts) >= 2 else "1h"
    reason_arg = parts[2].lower() if len(parts) >= 3 else "не указана"
    td = parse_time(duration_arg) or timedelta(hours=1)
    until = datetime.utcnow() + td
    target = message.reply_to_message.from_user
    try:
        bot.restrict_chat_member(
            message.chat.id,
            target.id,
            until_date=int(until.timestamp()),
            can_send_messages=False,
            can_send_media_messages=False,
            can_send_other_messages=False,
            can_add_web_page_previews=False
        )
    except:
        return
    dur_readable = human_duration(duration_arg)
    reason = ALLOWED_REASONS.get(reason_arg, reason_arg)
    moderator_display = get_username_display(message.from_user)
    user_name_part = get_username_display(target)
    out = (
        f"Пользователь ({user_name_part}) ограничен на {dur_readable}\n"
        f"Причина {reason}\n"
        f"Модератор {moderator_display}"
    )
    bot.send_message(message.chat.id, out, disable_web_page_preview=True)

@bot.message_handler(commands=['unmute'])
def cmd_unmute(message):
    if not is_chat_mod(message.from_user.id, message.chat.id):
        return
    target = None
    # Размут по reply
    if message.reply_to_message:
        target = message.reply_to_message.from_user
    # Размут по аргументу (ID или @username)
    else:
        parts = message.text.split()
        if len(parts) >= 2:
            arg = parts[1]
            try:
                if arg.startswith('@'):
                    member = bot.get_chat_member(message.chat.id, arg)
                    target = member.user
                else:
                    target = bot.get_chat_member(message.chat.id, int(arg)).user
            except:
                pass
    if not target:
        return
    try:
        bot.restrict_chat_member(
            message.chat.id,
            target.id,
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True
        )
        bot.send_message(message.chat.id, f"Пользователь {get_username_display(target)} размучен")
    except:
        return

@bot.message_handler(commands=['ban'])
def cmd_ban(message):
    if not is_chat_mod(message.from_user.id, message.chat.id):
        return
    if not message.reply_to_message:
        return
    target = message.reply_to_message.from_user
    try:
        bot.ban_chat_member(message.chat.id, target.id)
    except:
        return

@bot.message_handler(commands=['unban'])
def cmd_unban(message):
    if not is_chat_mod(message.from_user.id, message.chat.id):
        return
    parts = message.text.split()
    if len(parts) < 2:
        return
    arg = parts[1]
    try:
        if arg.startswith('@'):
            user_id = bot.get_chat_member(message.chat.id, arg).user.id
        else:
            user_id = int(arg)
        bot.unban_chat_member(message.chat.id, user_id)
        bot.send_message(message.chat.id, f"Пользователь {arg} разбанен")
    except:
        return

# ================= АВТОМАТИЧЕСКИЙ ФИЛЬТР =================
@bot.message_handler(func=lambda m: True, content_types=['text','sticker'])
def auto_filter(message):
    chat_id = message.chat.id
    add_top(message.from_user, chat_id)  # добавление в топ

    # Фильтр стикеров
    if message.content_type == 'sticker':
        mode = STICKER_LOCK.get(str(chat_id), {"all":False,"users":[]})
        if mode["all"] or message.from_user.id in mode["users"]:
            try:
                bot.delete_message(chat_id, message.message_id)
            except:
                pass
            return

    # Фильтр слов
    if message.content_type == 'text':
        txt = message.text.lower()
        if any(w in txt for w in WORD_FILTER):
            try:
                bot.delete_message(chat_id, message.message_id)
            except:
                pass
            # Автоматический мут на 3 часа
            td = timedelta(hours=3)
            until = datetime.utcnow() + td
            try:
                bot.restrict_chat_member(
                    chat_id,
                    message.from_user.id,
                    until_date=int(until.timestamp()),
                    can_send_messages=False,
                    can_send_media_messages=False,
                    can_send_other_messages=False,
                    can_add_web_page_previews=False
                )
                bot.send_message(chat_id, f"Пользователь {get_username_display(message.from_user)} ограничен на 3 часа за запрещённые слова")
            except:
                pass
            return

    # ================= ПРАВИЛА =================
    if message.text.startswith('+правила'):
        if not is_chat_mod(message.from_user.id, chat_id):
            return
        text = message.text[len('+правила'):].strip()
        if not text:
            return
        RULES[str(chat_id)] = text
        save_rules()
        bot.send_message(chat_id, "Правила обновлены")
        return

    if message.text.lower() == 'правила' or message.text.lower() == '+правила?':
        text = RULES.get(str(chat_id))
        if not text:
            bot.send_message(chat_id, "Правила ещё не заданы")
        else:
            bot.send_message(chat_id, f"Правила:\n{text}")
        return

    # ================= СТИКЕРЫ =================
    if message.text.startswith('+стикеры'):
        if not is_chat_mod(message.from_user.id, chat_id):
            return
        parts = message.text.split()
        mode = STICKER_LOCK.get(str(chat_id), {"all":False,"users":[]})
        if len(parts) == 1:
            mode["all"] = True
        elif len(parts) >= 2 and message.reply_to_message:
            mode["users"].append(message.reply_to_message.from_user.id)
        STICKER_LOCK[str(chat_id)] = mode
        save_stickers()
        return

    if message.text.startswith('-стикеры'):
        if not is_chat_mod(message.from_user.id, chat_id):
            return
        parts = message.text.split()
        mode = STICKER_LOCK.get(str(chat_id), {"all":False,"users":[]})
        if len(parts) == 1:
            mode["all"] = False
        elif len(parts) >= 2 and message.reply_to_message:
            if message.reply_to_message.from_user.id in mode["users"]:
                mode["users"].remove(message.reply_to_message.from_user.id)
        STICKER_LOCK[str(chat_id)] = mode
        save_stickers()
        return

# ================== ТОПЫ ==================
def add_top(user, chat_id):
    if user.is_bot:
        return
    now = datetime.utcnow().timestamp()
    chat_id_str = str(chat_id)
    user_id_str = str(user.id)
    
    if chat_id_str not in TOPS:
        TOPS[chat_id_str] = {}
    if user_id_str not in TOPS[chat_id_str]:
        TOPS[chat_id_str][user_id_str] = []
    
    TOPS[chat_id_str][user_id_str].append(now)
    save_tops()

def get_top(chat_id, period=None):
    chat_id_str = str(chat_id)
    now = datetime.utcnow().timestamp()
    results = []

    if chat_id_str not in TOPS:
        return []

    for user_id_str, times in TOPS[chat_id_str].items():
        if period:
            count = sum(1 for t in times if now - t <= period)
        else:
            count = len(times)
        if count > 0:
            results.append((int(user_id_str), count))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:10]

def format_top(chat_id, top_list):
    lines = []
    for i, (user_id, count) in enumerate(top_list, start=1):
        try:
            user = bot.get_chat_member(chat_id, user_id).user
            if getattr(user, "username", None):
                name = f'<a href="https://t.me/{user.username}">{user.first_name}</a>'
            else:
                name = user.first_name
        except:
            name = f"id{user_id}"
        lines.append(f"{i}. {name} — {count} сообщений")
    return "\n".join(lines)

@bot.message_handler(commands=['топ_день'])
def cmd_top_day(message):
    top_list = get_top(message.chat.id, 24*3600)
    if not top_list:
        bot.send_message(message.chat.id, "Нет сообщений за день")
        return
    bot.send_message(message.chat.id, "📊 Топ за день:\n" + format_top(message.chat.id, top_list), parse_mode='HTML')

@bot.message_handler(commands=['топ_неделя'])
def cmd_top_week(message):
    top_list = get_top(message.chat.id, 7*24*3600)
    if not top_list:
        bot.send_message(message.chat.id, "Нет сообщений за неделю")
        return
    bot.send_message(message.chat.id, "📊 Топ за неделю:\n" + format_top(message.chat.id, top_list), parse_mode='HTML')

@bot.message_handler(commands=['топ_месяц'])
def cmd_top_month(message):
    top_list = get_top(message.chat.id, 30*24*3600)
    if not top_list:
        bot.send_message(message.chat.id, "Нет сообщений за месяц")
        return
    bot.send_message(message.chat.id, "📊 Топ за месяц:\n" + format_top(message.chat.id, top_list), parse_mode='HTML')

@bot.message_handler(commands=['топ_все'])
def cmd_top_all(message):
    top_list = get_top(message.chat.id, None)
    if not top_list:
        bot.send_message(message.chat.id, "Нет сообщений за всё время")
        return
    bot.send_message(message.chat.id, "📊 Топ за всё время:\n" + format_top(message.chat.id, top_list), parse_mode='HTML')

# ================= ЗАПУСК БОТА =================
if __name__ == '__main__':
    bot.polling(none_stop=True)
    