# file: market_bot.py, runtime: Python 3.8+
import requests
import time
import json
import os

# ─── НАСТРОЙКИ ───────────────────────────────────────────────
TOKEN = "221:AAoG6SdVpviAZ5BQIaI_nS2CilcZUAe5m0l8gBkPte"
API_BASE = "https://api.dicegram.dpdns.org"
AUTHOR_TAG = "@lelush"
ADMIN_ID = 123456789 # ВПИШИ СВОЙ ID (чтобы уведомления шли тебе)

ORDERS_FILE = "orders.json"
NFT_DB = "nft_database.json"

# Создаем файлы
if not os.path.exists(ORDERS_FILE):
    with open(ORDERS_FILE, "w") as f: json.dump([], f)
if not os.path.exists(NFT_DB):
    with open(NFT_DB, "w") as f: json.dump([], f)

def call(method, **params):
    try:
        url = f"{API_BASE}/bot{TOKEN}/{method}"
        timeout_val = 65 if method == "getUpdates" else 20
        if "timeout" in params: del params["timeout"]
        response = requests.post(url, json=params, timeout=timeout_val)
        data = response.json()
        if not data.get("ok"): return None
        return data["result"]
    except: return None

# ─── СПИСОК NFT ──────────────────────────────────────────────
NFT_ITEMS = {
    "elixir": {"name": "Эликсир", "price": 100},
    "key": {"name": "Золотой Ключ", "price": 150},
    "sickle": {"name": "Лунный Серп", "price": 200},
    "planet": {"name": "Кольцевая планета", "price": 250},
    "ufo": {"name": "Тарелка пришельцев", "price": 300},
    "cup": {"name": "Кубок судьбы", "price": 350},
    "star_ball": {"name": "Звёздный шар", "price": 400},
    "diamond": {"name": "Бриллиант", "price": 500},
    "lamp": {"name": "Лампа джинна", "price": 600},
    "dragon": {"name": "Огненный дракон", "price": 750},
    "crown": {"name": "Королевская корона", "price": 1000},
    "dice": {"name": "Счастливый кубик", "price": 1200}
}

# ─── КЛАВИАТУРЫ ──────────────────────────────────────────────
def get_main_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "🛍 Маркет", "callback_data": "market"}],
            [
                {"text": "👤 Профиль", "callback_data": "profile"},
                {"text": "❤️ Поддержать автора", "callback_data": "donate_menu"}
            ]
        ]
    }

def get_market_keyboard():
    kb = []
    
    # Стандартные NFT
    items = list(NFT_ITEMS.items())
    for i in range(0, len(items), 2):
        row = []
        for key, data in items[i:i+2]:
            row.append({"text": f"💎 {data['name']}", "callback_data": f"nft_{key}"})
        kb.append(row)
    
    # NFT от админа из базы
    try:
        with open(NFT_DB, "r") as f: db = json.load(f)
        for i, nft in enumerate(db):
            kb.append([{"text": f"💎 {nft['name']}", "callback_data": f"nft_db_{i}"}])
    except: pass
    
    kb.append([{"text": "➕ Выставить свой NFT", "callback_data": "sell_my_nft"}])
    kb.append([{"text": "🔙 Назад в меню", "callback_data": "back_to_menu"}])
    return {"inline_keyboard": kb}

def get_nft_keyboard(nft_key):
    return {
        "inline_keyboard": [
            [{"text": "🛒 Купить", "callback_data": f"buy_{nft_key}"}],
            [{"text": "🔙 Назад к маркету", "callback_data": "market"}]
        ]
    }

def get_donate_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "10 ⭐", "callback_data": "donate_10"}, {"text": "50 ⭐", "callback_data": "donate_50"}],
            [{"text": "100 ⭐", "callback_data": "donate_100"}, {"text": "250 ⭐", "callback_data": "donate_250"}],
            [{"text": "✏️ Свое число", "callback_data": "donate_custom"}],
            [{"text": "🔙 Назад", "callback_data": "back_to_menu"}]
        ]
    }

offset = 0
waiting_custom_donate = set()
print("[MARKET] Запущен...")

while True:
    updates = call("getUpdates", offset=offset, timeout=30)
    if not updates:
        time.sleep(1)
        continue

    for upd in updates:
        offset = upd["update_id"] + 1
        msg = upd.get("message")
        pcq = upd.get("pre_checkout_query")
        cb = upd.get("callback_query")

        if pcq:
            call("answerPreCheckoutQuery", pre_checkout_query_id=pcq["id"], ok=True)

        if msg and msg.get("successful_payment"):
            pay = msg["successful_payment"]
            chat_id = msg["chat"]["id"]
            user = msg["from"]
            
            # Записываем заказ в файл, чтобы админ-бот увидел
            with open(ORDERS_FILE, "r") as f: orders = json.load(f)
            orders.append({
                "buyer_username": user.get("username", "anon"),
                "nft_name": "NFT", 
                "price": pay["total_amount"],
                "admin_id": ADMIN_ID,
                "notified": False
            })
            with open(ORDERS_FILE, "w") as f: json.dump(orders, f, ensure_ascii=False, indent=4)
            
            call("sendMessage", chat_id=chat_id, text="✅ Оплата прошла! Ожидай, админ скоро передаст NFT.")

        if msg and msg.get("text"):
            chat_id = msg["chat"]["id"]
            text = msg["text"]
            user_id = msg["from"]["id"]

            if text.startswith("/start"):
                welcome_text = (
                    "👋 **Привет! Я Lelush Market.**\n\n"
                    "🚀 **Первый маркет в DisGram**, где можно продавать и покупать NFT!\n\n"
                    "💰 **Наша комиссия:** всего 5%.\n\n"
                    "👇 Жми кнопки снизу, чтобы посмотреть маркет, профиль или поддержать автора.\n\n"
                    "🛍 Чтобы открыть маркет, напиши /market"
                )
                call("sendMessage", chat_id=chat_id, text=welcome_text, parse_mode="Markdown", reply_markup=get_main_keyboard())

            elif text.startswith("/market"):
                call("sendMessage", chat_id=chat_id, text="🛍 **Витрина маркета**\nВыбери NFT для просмотра:", parse_mode="Markdown", reply_markup=get_market_keyboard())

            elif user_id in waiting_custom_donate:
                if text.isdigit() and int(text) > 0:
                    amount = int(text)
                    waiting_custom_donate.remove(user_id)
                    call("sendInvoice", chat_id=chat_id, title="Донат", description="Поддержать автора ⭐", payload=f"donate_{amount}", currency="XTR", prices=[{"label": "Донат", "amount": amount}])
                else:
                    call("sendMessage", chat_id=chat_id, text="❌ Введи число.")

        if cb:
            call("answerCallbackQuery", callback_query_id=cb["id"])
            chat_id = cb["message"]["chat"]["id"]
            data = cb["data"]

            if data == "market":
                call("sendMessage", chat_id=chat_id, text="🛍 Маркет:", reply_markup=get_market_keyboard())

            elif data == "sell_my_nft":
                call("sendMessage", chat_id=chat_id, text="📢 Для выставления NFT напиши **@relay** и передай ему подарок.", parse_mode="Markdown")

            elif data.startswith("nft_"):
                key = data.replace("nft_", "")
                if key.startswith("db_"):
                    idx = int(key.split("_")[1])
                    with open(NFT_DB, "r") as f: db = json.load(f)
                    if idx < len(db):
                        nft = db[idx]
                        call("sendMessage", chat_id=chat_id, text=f"💎 {nft['name']}\nЦена: 100 ⭐", reply_markup=get_nft_keyboard(key))
                else:
                    nft = NFT_ITEMS.get(key)
                    if nft:
                        call("sendMessage", chat_id=chat_id, text=f"💎 {nft['name']}\nЦена: {nft['price']} ⭐", reply_markup=get_nft_keyboard(key))

            elif data.startswith("buy_"):
                key = data.replace("buy_", "")
                price = 100
                if key.startswith("db_"):
                    idx = int(key.split("_")[1])
                    with open(NFT_DB, "r") as f: db = json.load(f)
                    if idx < len(db): price = db[idx].get("price", 100)
                else:
                    nft = NFT_ITEMS.get(key)
                    if nft: price = nft['price']
                    
                call("sendInvoice", chat_id=chat_id, title="Покупка NFT", description="NFT", payload=data, currency="XTR", prices=[{"label": "NFT", "amount": price}])

            elif data == "profile":
                user = cb["from"]
                call("sendMessage", chat_id=chat_id, text=f"👤 **Профиль**\n\nID: `{user['id']}`\nБаланс: 0 ⭐", parse_mode="Markdown")

            elif data == "donate_menu":
                call("sendMessage", chat_id=chat_id, text="❤️ Выбери сумму:", reply_markup=get_donate_keyboard())

            elif data.startswith("donate_"):
                if data == "donate_custom":
                    waiting_custom_donate.add(user_id)
                    call("sendMessage", chat_id=chat_id, text="✏️ Введи сумму:")
                else:
                    amount = int(data.split("_")[1])
                    call("sendInvoice", chat_id=chat_id, title="Донат", description="Поддержать ⭐", payload=f"donate_{amount}", currency="XTR", prices=[{"label": "Донат", "amount": amount}])

            elif data == "back_to_menu":
                call("sendMessage", chat_id=chat_id, text="Главное меню:", reply_markup=get_main_keyboard())