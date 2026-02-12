import telebot
from telebot import types
import sqlite3
import time
import threading
import random

# --- НАСТРОЙКИ ---
TOKEN = '8140004748:AAEpCGgt3ehdEJJi92or79vg5lnj5fpK4bs'
BOT_USERNAME = 'pythonone34_bot' 
bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=50)
DB_FILE = 'empire_final_safe.db'

BIZ = {
    'coffee': {'name': '☕️ Кофейня', 'cost': 15000, 'inc': 7500},
    'car': {'name': '🚗 Автосалон', 'cost': 30000, 'inc': 15000},
    'hotel': {'name': '🏨 Отель', 'cost': 70000, 'inc': 35000},
    'oil': {'name': '🛢 Нефтевышка', 'cost': 1500000, 'inc': 750000}
}

CARS = {
    'toyota': {'name': '🚙 Toyota Camry', 'cost': 3500000},
    'bmw_m5': {'name': '🚀 BMW M5 F90', 'cost': 15000000},
    'lamb': {'name': '🏎 Lamborghini Urus', 'cost': 45000000},
    'bugatti': {'name': '🛸 Bugatti Chiron', 'cost': 500000000},
    'cls': {'name': '👑 Mercedes CLS 63 AMG', 'cost': 5000000000}
}

# --- БАЗА ДАННЫХ ---
def get_db():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL;')
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY, name TEXT, username TEXT, balance REAL DEFAULT 1000.0, 
                  last_collect INTEGER, last_bonus INTEGER DEFAULT 0,
                  coffee INTEGER DEFAULT 0, car INTEGER DEFAULT 0, hotel INTEGER DEFAULT 0, oil INTEGER DEFAULT 0,
                  referrer_id INTEGER DEFAULT 0)''')
    for car_id in CARS.keys():
        try: conn.execute(f"ALTER TABLE users ADD COLUMN {car_id} INTEGER DEFAULT 0")
        except: pass
    
    conn.execute('''CREATE TABLE IF NOT EXISTS promos (code TEXT PRIMARY KEY, prize INTEGER, uses INTEGER DEFAULT 1)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS used_promos (user_id INTEGER, code TEXT)''')
    conn.commit(); conn.close()

init_db()

def get_user(uid):
    conn = get_db(); user = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone(); conn.close()
    return user

def get_user_by_nick(nick):
    nick = nick.replace("@", "").lower(); conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE LOWER(username) = ?", (nick,)).fetchone(); conn.close()
    return user

def collect_profit(uid):
    u = get_user(uid)
    if not u: return 0
    now = int(time.time())
    income = (u['coffee']*8000 + u['car']*15000 + u['hotel']*35000 + u['oil']*800000)
    profit = (income / 3600) * (now - u['last_collect'])
    new_bal = u['balance'] + profit
    conn = get_db(); conn.execute("UPDATE users SET balance=?, last_collect=? WHERE id=?", (new_bal, now, uid)); conn.commit(); conn.close()
    return new_bal

@bot.message_handler(commands=['start'])
def start(message):
    uid = message.chat.id; u = get_user(uid); uname = message.from_user.first_name; unick = message.from_user.username
    if not u:
        ref_id = 0; args = message.text.split()
        if len(args) > 1 and args[1].isdigit():
            ref_id = int(args[1])
            if ref_id != uid:
                conn = get_db(); conn.execute("UPDATE users SET balance = balance + 50000 WHERE id = ?", (ref_id,)); conn.commit(); conn.close()
        conn = get_db(); conn.execute("INSERT INTO users (id, name, username, last_collect, last_bonus, referrer_id) VALUES (?, ?, ?, ?, ?, ?)", (uid, uname, unick, int(time.time()), 0, ref_id)); conn.commit(); conn.close()
    bot.send_message(uid, f"👑 Привет, {uname}! В 15 лет ты ушёл со школы и пошёл учиться на сварщика, мечтая о любимой тачке и своём бизнесе.", reply_markup=main_kb())

def main_kb():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    markup.add("📊 Профиль", "⚒ Работа", "🏢 Бизнес", "🏎 Автосалон", "🎰 Казино", "🎁 Бонус", "🏆 Топ", "🤝 Рефы", "💸 Перевод", "🎫 Промо", "📦 Кейс")
    return markup

@bot.message_handler(content_types=['text'])
def handle_text(message):
    uid = message.chat.id; bal = collect_profit(uid); u = get_user(uid)
    if not u: return
    print(f"[{time.strftime('%H:%M:%S')}] {u['name']} (@{u['username']}): {message.text}")

    if message.text == "📊 Профиль":
        inc = (u['coffee']*8000 + u['car']*15000 + u['hotel']*35000 + u['oil']*800000)
        garage = [f"{cinfo['name']} ({u[cid]})" for cid, cinfo in CARS.items() if u[cid] > 0]
        garage_text = "\n🏎 Гараж: " + (", ".join(garage) if garage else "Пусто")
        bot.send_message(uid, f"👤 **{u['name']}**\n💰 Баланс: {int(bal):,} $\n📈 Доход: {int(inc)} $/ч\n🆔 ID: `{uid}`{garage_text}", parse_mode="Markdown")

    elif message.text == "🤝 Рефы":
        ref_link = f"tg://resolve?domain={BOT_USERNAME}&start={uid}"
        conn = get_db(); count = conn.execute("SELECT COUNT(*) as cnt FROM users WHERE referrer_id = ?", (uid,)).fetchone()['cnt']; conn.close()
        bot.send_message(uid, f"🤝 **Реферальная система**\n\nПриглашено: {count} чел.\n💰 Бонус за друга: 50,000$\n🔗 Твоя ссылка:\n`{ref_link}`", parse_mode="Markdown")

    elif message.text == "💸 Перевод":
        bot.send_message(uid, "Используй формат: `отправить @user сумма`", parse_mode="Markdown")

    elif message.text.lower().startswith("отправить"):
        try:
            p = message.text.split(); t_raw = p[1]; amt = int(p[2])
            target = get_user(int(t_raw)) if t_raw.isdigit() else get_user_by_nick(t_raw)
            if target and 0 < amt <= bal and target['id'] != uid:
                conn = get_db(); conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (amt, uid)); conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (amt, target['id'])); conn.commit(); conn.close()
                bot.send_message(uid, f"✅ Отправлено {amt:,}$!"); bot.send_message(target['id'], f"💰 Вам перевели {amt:,}$!")
            else: bot.send_message(uid, "❌ Ошибка")
        except: bot.send_message(uid, "⚠️ Формат: `отправить @user сумма`")

    elif message.text == "🏎 Автосалон":
        m = types.InlineKeyboardMarkup(row_width=1)
        for k, v in CARS.items(): m.add(types.InlineKeyboardButton(f"{v['name']} — {v['cost']:,}$", callback_data=f"carbuy_{k}"))
        bot.send_message(uid, "🏎 **Выберите автомобиль:**", reply_markup=m, parse_mode="Markdown")

    elif message.text == "🏢 Бизнес":
        m = types.InlineKeyboardMarkup(row_width=1)
        for k, v in BIZ.items(): m.add(types.InlineKeyboardButton(f"{v['name']} — {v['cost']:,}$", callback_data=f"buy_{k}"))
        bot.send_message(uid, "🏭 Магазин:", reply_markup=m)

    elif message.text == "🎰 Казино":
        m = types.InlineKeyboardMarkup(row_width=1)
        m.add(types.InlineKeyboardButton("🎰 1,000,000$ (x4)", callback_data="gam_1000000"), types.InlineKeyboardButton("🎰 10,000,000$ (x4)", callback_data="gam_10000000"), types.InlineKeyboardButton("🎰 СЛОТ СПЕЦ ДЛЯ ТИМАТИ (50,000,000$)", callback_data="gam_50000000"), types.InlineKeyboardButton("🎰 Своя ставка", callback_data="gam_custom"))
        bot.send_message(uid, "🎰 Удачи!", reply_markup=m)

    elif message.text == "📦 Кейс":
        m = types.InlineKeyboardMarkup(); m.add(types.InlineKeyboardButton("📦 Открыть Кейс (300,000,000$)", callback_data="case_open"))
        bot.send_message(uid, "📦 **Автомобильный кейс**\n\nВнутри может быть любая машина — от Camry до CLS 63 AMG!", reply_markup=m, parse_mode="Markdown")

    elif message.text == "⚒ Работа":
        welding_phrases = ["👨‍🏭 Ты идеально заварил трубу!", "⚡️ Электрод не прилип! Красота.", "🔧 Ты исправил косяк другого сварщика.", "🦾 Смена прошла успешно.", "🔥 Ты сварил мощный каркас."]
        earn = random.randint(10, 50); conn = get_db(); conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (earn, uid)); conn.commit(); conn.close()
        bot.send_message(uid, f"{random.choice(welding_phrases)}\n💰 Зарплата: +{earn}$")

    elif message.text == "🎁 Бонус":
        now = int(time.time()); wait = 3 * 3600
        if now - u['last_bonus'] < wait:
            rem = wait - (now - u['last_bonus']); bot.send_message(uid, f"⏳ Бонус будет доступен через {rem//3600}ч. {(rem%3600)//60}мин.")
        else:
            priz = random.randint(10000, 20000); conn = get_db(); conn.execute("UPDATE users SET balance=balance+?, last_bonus=? WHERE id=?", (priz, now, uid)); conn.commit(); conn.close()
            bot.send_message(uid, f"🎁 Бонус: +{priz}$")

    elif message.text == "🏆 Топ":
        conn = get_db(); top = conn.execute("SELECT name, balance FROM users ORDER BY balance DESC LIMIT 10").fetchall(); conn.close()
        res = "🏆 **Топ богачей:**\n"
        for i, r in enumerate(top, 1): res += f"{i}. {r['name']} — {int(r['balance']):,}$ \n"
        bot.send_message(uid, res, parse_mode="Markdown")

    elif message.text == "🎫 Промо":
        msg = bot.send_message(uid, "Введите промокод:"); bot.register_next_step_handler(msg, use_promo)

def use_promo(message):
    uid = message.chat.id; code = message.text.strip(); conn = get_db()
    used = conn.execute("SELECT * FROM used_promos WHERE user_id = ? AND code = ?", (uid, code)).fetchone()
    if used:
        conn.close(); bot.send_message(uid, "❌ Вы уже активировали этот промокод!"); return
    promo = conn.execute("SELECT * FROM promos WHERE code = ?", (code,)).fetchone()
    if promo and promo['uses'] > 0:
        conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (promo['prize'], uid))
        conn.execute("INSERT INTO used_promos (user_id, code) VALUES (?, ?)", (uid, code))
        if promo['uses'] <= 1: conn.execute("DELETE FROM promos WHERE code=?", (code,))
        else: conn.execute("UPDATE promos SET uses=uses-1 WHERE code=?", (code,))
        conn.commit(); conn.close()
        bot.send_message(uid, f"✅ Успешно! +{promo['prize']:,}$")
    else: conn.close(); bot.send_message(uid, "❌ Код не найден или закончился.")

def custom_bet(message):
    uid = message.chat.id
    try:
        bet = int(message.text)
        if bet < 100: bot.send_message(uid, "❌ Минимум 100$"); return
        collect_profit(uid); u = get_user(uid)
        if u['balance'] >= bet:
            win = random.random() < 0.25; p = (bet*3) if win else -bet
            conn = get_db(); conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (p, uid)); conn.commit(); conn.close()
            bot.send_message(uid, f"{'🎉 КУШ ' + str(bet*4) if win else '💀 Минус ' + str(bet)} $")
        else: bot.send_message(uid, "❌ Мало денег!")
    except: bot.send_message(uid, "⚠️ Числом!")

@bot.callback_query_handler(func=lambda c: True)
def handle_calls(c):
    uid = c.message.chat.id; collect_profit(uid); u = get_user(uid); data = c.data.split('_')
    if data[0] == 'buy':
        k = data[1]
        if u['balance'] >= BIZ[k]['cost']:
            conn = get_db(); conn.execute(f"UPDATE users SET balance=balance-?, {k}={k}+1 WHERE id=?", (BIZ[k]['cost'], uid)); conn.commit(); conn.close()
            bot.answer_callback_query(c.id, "✅ Куплено")
        else: bot.answer_callback_query(c.id, "❌ Мало денег", show_alert=True)
    elif data[0] == 'carbuy':
        k = data[1]
        if u['balance'] >= CARS[k]['cost']:
            conn = get_db(); conn.execute(f"UPDATE users SET balance=balance-?, {k}={k}+1 WHERE id=?", (CARS[k]['cost'], uid)); conn.commit(); conn.close()
            bot.answer_callback_query(c.id, f"✅ {CARS[k]['name']} куплена!", show_alert=True)
        else: bot.answer_callback_query(c.id, "❌ Не хватает денег!", show_alert=True)
    elif data[0] == 'case' and data[1] == 'open':
        price = 300000000
        if u['balance'] >= price:
            conn = get_db(); conn.execute("UPDATE users SET balance=balance-? WHERE id=?", (price, uid)); conn.commit(); conn.close()
            msg = bot.send_message(uid, "📦 Крутим кейс...\n[⬜️⬜️⬜️⬜️⬜️⬜️⬜️]")
            time.sleep(1); bot.edit_message_text("📦 Крутим кейс...\n[🟩🟩⬜️⬜️⬜️⬜️⬜️]", uid, msg.message_id)
            time.sleep(1); bot.edit_message_text("📦 Крутим кейс...\n[🟩🟩🟩🟩⬜️⬜️⬜️]", uid, msg.message_id)
            win_k = random.choices(['toyota', 'bmw_m5', 'lamb', 'bugatti', 'cls'], weights=[40, 30, 20, 7, 3])[0]
            conn = get_db(); conn.execute(f"UPDATE users SET {win_k}={win_k}+1 WHERE id=?", (uid,)); conn.commit(); conn.close()
            bot.edit_message_text(f"🎁 **ТВОЙ ПРИЗ:**\n{CARS[win_k]['name']}!", uid, msg.message_id, parse_mode="Markdown")
        else: bot.answer_callback_query(c.id, "❌ Мало денег!", show_alert=True)
    elif data[0] == 'gam':
        if data[1] == 'custom':
            bot.answer_callback_query(c.id); msg = bot.send_message(uid, "📝 Ставка:"); bot.register_next_step_handler(msg, custom_bet)
        else:
            bet = int(data[1])
            if u['balance'] >= bet:
                win = random.random() < 0.25; p = (bet*3) if win else -bet
                conn = get_db(); conn.execute("UPDATE users SET balance=balance+? WHERE id=?", (p, uid)); conn.commit(); conn.close()
                bot.edit_message_text(f"{'🎉 КУШ ' + str(bet*4) if win else '💀 Минус ' + str(bet)} $", uid, c.message.id)
            else: bot.answer_callback_query(c.id, "❌ Мало денег", show_alert=True)

def sender():
    print("📢 Админ-консоль готова! Формат: promo КОД СУММА КОЛ-ВО")
    while True:
        try:
            cmd = input().strip()
            if not cmd: continue
            if cmd.lower().startswith("promo "):
                parts = cmd.split()
                if len(parts) < 4: print("⚠️ Ошибка! Нужно: promo КОД СУММА КОЛ-ВО"); continue
                c_code, c_prize, c_uses = parts[1], int(parts[2]), int(parts[3])
                conn = get_db(); conn.execute("INSERT INTO promos (code, prize, uses) VALUES (?, ?, ?)", (c_code, c_prize, c_uses)); conn.commit(); conn.close()
                print(f"✅ Промокод '{c_code}' на {c_prize}$ ({c_uses} шт) создан!")
            else:
                conn = get_db(); users = conn.execute("SELECT id FROM users").fetchall(); conn.close()
                for r in users:
                    try: bot.send_message(r['id'], f"📣 **АДМИН:**\n{cmd}")
                    except: pass
                print(f"✅ Рассылка отправлена {len(users)} чел.")
        except Exception as e: print(f"❌ Ошибка в консоли: {e}")

if __name__ == '__main__':
    threading.Thread(target=sender, daemon=True).start()
    bot.infinity_polling(none_stop=True)
