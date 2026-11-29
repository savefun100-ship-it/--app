import socket
old_getaddrinfo = socket.getaddrinfo
def new_getaddrinfo(*args, **kwargs):
    responses = old_getaddrinfo(*args, **kwargs)
    return [r for r in responses if r == socket.AF_INET]
socket.getaddrinfo = new_getaddrinfo

import json
import logging
import os
import time
import urllib.request
from datetime import datetime
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

TOKEN = os.environ.get("MSANA_BOT_TOKEN", "9275528514:AAE3TrdZRLByVBJUPtL6VrFx0Q_ThwwdF2U")
STAFF_GROUP_ID = -1003938928447
OWNER_ID = 7585488033
SALES_FILE = "/data/data/com.termux/files/home/msana_sales.json"
ORDERS_FILE = "/data/data/com.termux/files/home/msana_orders.json"
WEBAPP_URL = "https://github.io"
NETLIFY_STATUS_URL = f"{WEBAPP_URL.rstrip('/')}/.netlify/functions/order-status"

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

MENU = {
    "cat_breakfast": {
        "title": "🍳 ቁርስ (Breakfast)",
        "items": {
            "senber_half": {"name": "ሠንበር 1/2", "price": 650},
            "senber_quarter": {"name": "ሠንበር 1/4", "price": 400},
            "dulet": {"name": "ዱለት", "price": 370},
            "special_dulet": {"name": "ስፔሻል ዱለት", "price": 420},
            "enkulal_firfir": {"name": "እንቁላል ፍርፍር", "price": 250},
            "enkulal_besiga": {"name": "እንቁላል በስጋ", "price": 370},
            "be_enkulal_sils": {"name": "በእንቁላል ስልስ", "price": 300},
            "special_chechebsa": {"name": "ስፔሻል ጨጨብሳ", "price": 320},
            "chechebsa": {"name": "ጨጨብሳ", "price": 270},
            "timatim_sils": {"name": "ቲማቲም ስልስ", "price": 250},
            "firfir": {"name": "ፍርፍር", "price": 220},
            "yekurs_combo": {"name": "የቁርስ combo", "price": 460},
            "ruz_tibs_be_enkulal": {"name": "ሩዝ ጥብስ በእንቁላል", "price": 320},
        },
    },
    "cat_fasting": {
        "title": "🥗 የጾም (Fasting)",
        "items": {
            "tegabino": {"name": "ተጋቢኖ", "price": 320},
            "shiro": {"name": "ሽሮ", "price": 260},
            "shiro_shifnfn": {"name": "ሽሮ ሽፍንፍን", "price": 280},
            "gomen": {"name": "ጎመን", "price": 260},
            "dirkosh": {"name": "ድርቆሽ", "price": 270},
            "timatim": {"name": "ቲማቲም", "price": 220},
            "soya_tibs": {"name": "ሶያ ጥብስ", "price": 260},
            "dinich_tibs_firfir": {"name": "ድንች ጥብስ ፍርፍር", "price": 280},
            "ruz_tibs_atkilt": {"name": "ሩዝ ጥብስ በአትክልት", "price": 270},
            "ruz_tibs_soya": {"name": "ሩዝ ጥብስ በሶያ", "price": 300},
            "pasta_besigo": {"name": "ፖስታ በስጎ", "price": 240},
            "pasta_be_atkilt": {"name": "ፖስታ በአትክልት", "price": 270},
            "pasta_besoya": {"name": "ፖስታ በሶያ", "price": 300},
        },
    },
    "cat_nonfasting": {
        "title": "🥩 የፍስክ (Non-Fasting)",
        "items": {
            "tibs": {"name": "ጥብስ", "price": 380},
            "minchet": {"name": "ምንቸት", "price": 350},
            "banatu": {"name": "ባናቱ", "price": 430},
            "tibs_firfir": {"name": "ጥብስ ፍርፍር", "price": 350},
            "bozena": {"name": "ቦዘና", "price": 350},
            "gomen_besiga": {"name": "ጎመን በስጋ", "price": 370},
            "ruz_tibs_besiga": {"name": "ሩዝ ጥብስ በስጋ", "price": 370},
            "dirkosh_besiga": {"name": "ድርቆሽ በስጋ", "price": 420},
            "pasta_besiga": {"name": "ፓስታ በስጋ", "price": 330},
            "shiro_bekibe": {"name": "ሽሮ በቅቤ", "price": 300},
            "dirkosh_bekibe": {"name": "ድርቆሽ በቅቤ", "price": 330},
        },
    },
    "cat_agelgil": {
        "title": "🧺 አገልግል (Agelgil)",
        "items": {
            "agelgil_full": {"name": "የፍስክ ሙሉ (Full)", "price": 850},
            "agelgil_half": {"name": "የፍስክ ግማሽ (Half)", "price": 500},
        },
    },
    "cat_drinks": {
        "title": "🥤 መጠጦች (Drinks)",
        "items": {
            "water_2l": {"name": "ውሀ Water 2L", "price": 70},
            "water_1l": {"name": "ውሀ Water 1L", "price": 60},
            "water_half": {"name": "ውሀ Water 1/2", "price": 50},
            "softdrink": {"name": "ለስላሳ Softdrink", "price": 80},
            "single": {"name": "ሲንግል Single", "price": 60},
            "beer": {"name": "ቢራ Beer", "price": 120},
            "special_beer": {"name": "ስፔሻል ቢራ Special Beer", "price": 130},
            "ariki": {"name": "አረቄ Ariki", "price": 70},
            "coffee": {"name": "ቡና Coffee", "price": 50},
            "tea": {"name": "ሻይ Tea", "price": 40},
        },
    },
}


def load_json_list(path):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as exc:
            logging.warning("Failed reading %s: %s", path, exc)
    return []


def load_json_dict(path):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as exc:
            logging.warning("Failed reading %s: %s", path, exc)
    return {}


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


DAILY_SALES = load_json_list(SALES_FILE)
ACTIVE_ORDERS = load_json_dict(ORDERS_FILE)
USER_CARTS, USER_META, AWAITING_RECEIPT, AWAITING_NOTE = {}, {}, set(), set()
BOT_OPEN = True


def sync_order_to_netlify(payload: dict):
    try:
        req = urllib.request.Request(
            NETLIFY_STATUS_URL,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            resp.read()
    except Exception as exc:
        logging.warning("Netlify status sync failed: %s", exc)


def create_order_record(user_id: int, user_name: str, table_info: str, total: int, payment_method: str, items_list: list, note_info: str = "None") -> str:
    order_id = f"ORD{int(time.time()) % 100000}{user_id % 100}"
    record = {
        "order_id": order_id,
        "user_id": user_id,
        "user_name": user_name,
        "table": table_info,
        "note": note_info,
        "total": total,
        "payment": payment_method,
        "items": items_list,
        "status": "pending",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    ACTIVE_ORDERS[order_id] = record
    save_json(ORDERS_FILE, ACTIVE_ORDERS)
    sync_order_to_netlify(record)
    return order_id


def update_order_status(order_id: str, user_id: int, new_status: str, staff_name: str = ""):
    target = ACTIVE_ORDERS.get(order_id) if order_id else None
    if not target:
        matching = [o for o in ACTIVE_ORDERS.values() if o.get("user_id") == user_id]
        if matching:
            target = matching[-1]
    if target:
        target["status"] = new_status
        target["updated_by"] = staff_name
        target["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_json(ORDERS_FILE, ACTIVE_ORDERS)
        sync_order_to_netlify(target)
        return target["order_id"], target.get("table", "")
    return order_id, ""


def miniapp_status_url(order_id: str, status: str, table_name: str = "") -> str:
    base = WEBAPP_URL.rstrip("/")
    q = f"order_id={order_id}&status={status}&user_id={''}"
    if table_name:
        from urllib.parse import quote
        q += f"&table={quote(table_name)}"
    return f"{base}/?{q}"


def is_staff_or_owner(update: Update) -> bool:
    chat_id = update.effective_chat.id if update.effective_chat else None
    user_id = update.effective_user.id if update.effective_user else None
    return chat_id == STAFF_GROUP_ID or user_id == OWNER_ID


def get_item(item_id):
    for cat in MENU.values():
        if item_id in cat["items"]:
            return cat["items"][item_id]
    return None


def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🍽️ Menu / ሜኑ", callback_data="show_menu")],
        [InlineKeyboardButton("🛒 View Cart / ቅርጫት", callback_data="view_cart")],
        [InlineKeyboardButton("📅 Reserve Table / ቦታ ያዙ", callback_data="reserve_table")],
        [InlineKeyboardButton("🔔 Call Waiter / አስተናጋጅ ጥራ", callback_data="call_waiter")],
    ])


def categories_keyboard():
    buttons = [[InlineKeyboardButton(cat["title"], callback_data=cid)] for cid, cat in MENU.items()]
    buttons.append([InlineKeyboardButton("🛒 View Cart", callback_data="view_cart")])
    return InlineKeyboardMarkup(buttons)


def map_miniapp_id(iid):
    all_keys = [k for c in MENU.values() for k in c["items"].keys()]
    non_drink_keys = [k for cid, c in MENU.items() if cid != "cat_drinks" for k in c["items"].keys()]
    drink_keys = list(MENU["cat_drinks"]["items"].keys())
    if iid in all_keys:
        return iid
    if iid.startswith("m") and iid[1:].isdigit():
        idx = int(iid[1:]) - 1
        if 0 <= idx < len(non_drink_keys):
            return non_drink_keys[idx]
    if iid.startswith("d") and iid[1:].isdigit():
        idx = int(iid[1:]) - 1
        if 0 <= idx < len(drink_keys):
            return drink_keys[idx]
    return iid


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and context.args and context.args[0].startswith("w_"):
        if not BOT_OPEN:
            return await update.message.reply_text("🔴 Sorry, Msana Restaurant is currently closed for orders.")
        parts = context.args[0].split("_")
        if len(parts) >= 4:
            uid = update.effective_user.id
            tbl_raw = parts[-3]
            table_label = "Takeaway / Delivery" if "Takeaway" in tbl_raw else tbl_raw.replace("Table", "Table ")
            pay_label = "📲 Telebirr (0911043647)" if parts[-2] == "TB" else "💵 Cash / At Table"
            cart = {}
            for pair in parts[-1].split("-"):
                if "x" in pair:
                    raw_id, q = pair.split("x", 1)
                    if q.isdigit() and int(q) > 0:
                        real_id = map_miniapp_id(raw_id)
                        cart[real_id] = cart.get(real_id, 0) + int(q)
            if cart:
                USER_CARTS[uid] = cart
                USER_META[uid] = {"table": table_label, "note": "Ordered via Mini App"}
                return await finalize_order(update, context, pay_label)

    status = "" if BOT_OPEN else "\n\n🔴 Note: Restaurant ordering is currently CLOSED."
    text = f"👋 Welcome to Msana Restaurant!\nእንኳን ወደ ምሳና ሬስቶራንት በደህና መጡ!\n\nChoose an option below:{status}"
    if update.message:
        wkb = ReplyKeyboardMarkup(
            [[KeyboardButton("📱 Open Visual Mini App", web_app=WebAppInfo(url=WEBAPP_URL))]],
            resize_keyboard=True,
        )
        await update.message.reply_text("👇 Tap Open Visual Mini App below to open the visual menu!", reply_markup=wkb)
        await update.message.reply_text(text, reply_markup=main_menu_keyboard())
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=main_menu_keyboard())


async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not BOT_OPEN:
        msg = "🔴 Sorry, Msana Restaurant is currently closed for orders."
        return await (update.message.reply_text(msg) if update.message else update.callback_query.answer(msg, show_alert=True))
    text = "📋 Select a Category / ምድብ ይምረጡ:"
    if update.message:
        await update.message.reply_text(text, reply_markup=categories_keyboard())
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=categories_keyboard())


async def show_category_items(query, cat_id):
    cat = MENU[cat_id]
    buttons = [
        [InlineKeyboardButton(f"{v['name']} — {v['price']} ETB ➕", callback_data=f"add_{k}")]
        for k, v in cat["items"].items()
    ]
    buttons += [
        [InlineKeyboardButton("⬅️ Back to Categories", callback_data="show_menu")],
        [InlineKeyboardButton("🛒 View Cart", callback_data="view_cart")],
    ]
    await query.edit_message_text(f"{cat['title']}\nTap an item to add it to your cart:", reply_markup=InlineKeyboardMarkup(buttons))


async def view_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cart = USER_CARTS.get(update.effective_user.id, {})
    if not cart:
        text = "🛒 Your cart is currently empty."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🍽️ Browse Menu", callback_data="show_menu")]])
    else:
        lines, total = ["🛒 Your Order Cart:\n"], 0
        for iid, qty in cart.items():
            item = get_item(iid)
            if item:
                sub = item["price"] * qty
                total += sub
                lines.append(f"• {item['name']} x{qty} = {sub} ETB")
        lines.append(f"\n💰 Total: {total} ETB")
        text = "\n".join(lines)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Checkout / Order", callback_data="choose_table")],
            [InlineKeyboardButton("🗑️ Clear Cart", callback_data="clear_cart")],
            [InlineKeyboardButton("➕ Add More Items", callback_data="show_menu")],
        ])
    if update.message:
        await update.message.reply_text(text, reply_markup=kb)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=kb)


async def choose_table(query, context):
    if not BOT_OPEN:
        return await query.answer("🔴 Ordering is currently closed.", show_alert=True)
    if not USER_CARTS.get(query.from_user.id):
        return await query.answer("Your cart is empty!", show_alert=True)
    rows = [[InlineKeyboardButton(f"🪑 Table {i}", callback_data=f"tbl_Table {i}") for i in range(r, r + 3)] for r in range(1, 16, 3)]
    rows.append([InlineKeyboardButton("🥡 Takeaway / Delivery", callback_data="tbl_Takeaway / Delivery")])
    rows.append([InlineKeyboardButton("⬅️ Back to Cart", callback_data="view_cart")])
    await query.edit_message_text("🪑 Select Your Table or Order Type:", reply_markup=InlineKeyboardMarkup(rows))


async def ask_note_step(target, uid):
    is_query = hasattr(target, "edit_message_text")
    meta = USER_META.get(uid, {})
    note_preview = f"\n📝 Current Note: {meta['note']}" if meta.get("note") else ""
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✍️ Write Last-Minute Note", callback_data="write_note")],
        [InlineKeyboardButton("💳 Continue to Payment ➡️", callback_data="choose_payment")],
        [InlineKeyboardButton("⬅️ Change Table", callback_data="choose_table")],
    ])
    text = f"📍 Order Type: {meta.get('table', 'N/A')}{note_preview}\n\nAdd a last-minute message/note for the kitchen or continue to payment:"
    await (target.edit_message_text(text, reply_markup=kb) if is_query else target.reply_text(text, reply_markup=kb))


async def choose_payment(query, context):
    cart = USER_CARTS.get(query.from_user.id, {})
    if not cart:
        return await query.answer("Your cart is empty!", show_alert=True)
    total = sum(get_item(iid)["price"] * qty for iid, qty in cart.items() if get_item(iid))
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📱 Pay with Telebirr (0911043647)", callback_data="pay_telebirr")],
        [InlineKeyboardButton("💵 Pay Cash / At Table", callback_data="pay_cash")],
        [InlineKeyboardButton("⬅️ Back", callback_data="back_to_note")],
    ])
    await query.edit_message_text(f"💳 Choose Payment Method\n\n💰 Total Amount: {total} ETB", reply_markup=kb)


async def show_telebirr_info(query, context):
    user = query.from_user
    cart = USER_CARTS.get(user.id, {})
    if not cart:
        return await query.answer("Your cart is empty!", show_alert=True)
    total = sum(get_item(iid)["price"] * qty for iid, qty in cart.items() if get_item(iid))
    AWAITING_RECEIPT.add(user.id)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Confirm Transfer (No Screenshot)", callback_data="submit_telebirr")],
        [InlineKeyboardButton("💵 Switch to Cash", callback_data="pay_cash")],
        [InlineKeyboardButton("⬅️ Back", callback_data="choose_payment")],
    ])
    await query.edit_message_text(
        f"📱 Telebirr Payment Details\n\n📞 Number: 0911043647\n💰 Amount: {total} ETB\n\n"
        f"Pay via Telebirr App or dial *127#, then send your receipt screenshot/SMS here OR tap ✅ Confirm Transfer:",
        reply_markup=kb,
    )


async def finalize_order(target, context, payment_method, photo_file_id=None):
    is_query = hasattr(target, "from_user") and hasattr(target, "edit_message_text")
    user = target.from_user
    AWAITING_RECEIPT.discard(user.id)
    AWAITING_NOTE.discard(user.id)
    cart = USER_CARTS.get(user.id, {})
    if not cart:
        return
    meta = USER_META.pop(user.id, {})
    table_info, note_info = meta.get("table", "Not specified"), meta.get("note", "None")
    lines, total, items_list = [], 0, []
    for iid, qty in cart.items():
        item = get_item(iid)
        if item:
            sub = item["price"] * qty
            total += sub
            lines.append(f"- {item['name']} x{qty} ({sub} ETB)")
            items_list.append({"name": item["name"], "qty": qty, "price": item["price"]})

    order_id = create_order_record(user.id, user.full_name, table_info, total, payment_method, items_list, note_info)
    DAILY_SALES.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "order_id": order_id,
        "user": user.full_name,
        "table": table_info,
        "total": total,
        "pay": payment_method,
    })
    save_json(SALES_FILE, DAILY_SALES)
    USER_CARTS[user.id] = {}

    order_text = (
        f"🆔 Order: {order_id}\n"
        + "\n".join(lines)
        + f"\n\n🪑 Location: {table_info}\n📝 Note: {note_info}\n💰 Total: {total} ETB\n💳 Payment: {payment_method}"
    )
    cust_msg = f"⏳ Order Sent to Kitchen!\n\n{order_text}\n\nWaiting for staff confirmation..."
    await (target.edit_message_text(cust_msg, reply_markup=main_menu_keyboard()) if is_query else target.reply_text(cust_msg, reply_markup=main_menu_keyboard()))

    staff_kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Accept Order", callback_data=f"staff_ok_{user.id}_{order_id}"),
        InlineKeyboardButton("❌ Reject Order", callback_data=f"staff_no_{user.id}_{order_id}"),
    ]])
    if photo_file_id:
        await context.bot.send_photo(
            chat_id=STAFF_GROUP_ID,
            photo=photo_file_id,
            caption=f"🧾 Telebirr Receipt from {user.full_name} ({table_info}) [{order_id}]",
        )
    await context.bot.send_message(
        chat_id=STAFF_GROUP_ID,
        text=f"🔔 New Order from {user.full_name} (@{user.username or 'N/A'})\n\n{order_text}",
        reply_markup=staff_kb,
    )


async def webapp_data_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not BOT_OPEN:
        return await update.message.reply_text("🔴 Sorry, Msana Restaurant is currently closed.")
    data = json.loads(update.effective_message.web_app_data.data)
    items_list = data.get("items", [])
    lines = [f"- {it['name']} x{it['qty']} ({it['price'] * it['qty']} ETB)" for it in items_list]
    total = data["total"]
    table_info = data.get("table", "N/A")
    pay = data.get("payment", "Cash")
    note = data.get("note", "None")

    order_id = create_order_record(user.id, user.full_name, table_info, total, pay, items_list, note)
    DAILY_SALES.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "order_id": order_id,
        "user": user.full_name,
        "table": table_info,
        "total": total,
        "pay": pay,
    })
    save_json(SALES_FILE, DAILY_SALES)

    order_text = (
        f"🆔 Order: {order_id}\n"
        + "\n".join(lines)
        + f"\n\n🪑 Location: {table_info}\n📝 Note: {note}\n💰 Total: {total} ETB\n💳 Payment: {pay}"
    )
    if "Telebirr" in pay:
        AWAITING_RECEIPT.add(user.id)

    await update.message.reply_text(
        f"⏳ Order Sent to Kitchen!\n\n{order_text}\n\nWaiting for staff confirmation...",
        reply_markup=main_menu_keyboard(),
    )
    staff_kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Accept Order", callback_data=f"staff_ok_{user.id}_{order_id}"),
        InlineKeyboardButton("❌ Reject Order", callback_data=f"staff_no_{user.id}_{order_id}"),
    ]])
    await context.bot.send_message(
        chat_id=STAFF_GROUP_ID,
        text=f"🔔 Mini App Order from {user.full_name} (@{user.username or 'N/A'})\n\n{order_text}",
        reply_markup=staff_kb,
    )


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid in AWAITING_NOTE:
        AWAITING_NOTE.discard(uid)
        USER_META.setdefault(uid, {})["note"] = update.message.text.strip()
        await ask_note_step(update.message, uid)
    elif uid in AWAITING_RECEIPT:
        AWAITING_RECEIPT.discard(uid)
        if USER_CARTS.get(uid):
            await finalize_order(update.message, context, f"📱 Telebirr SMS/Ref: {update.message.text.strip()[:80]}")
        else:
            await context.bot.send_message(
                chat_id=STAFF_GROUP_ID,
                text=f"🧾 Telebirr SMS/Ref from {update.effective_user.full_name}:\n{update.message.text.strip()}",
            )
            await update.message.reply_text("✅ Telebirr payment confirmation sent to staff!")


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid in AWAITING_RECEIPT:
        if USER_CARTS.get(uid):
            await finalize_order(
                update.message,
                context,
                "📱 Telebirr (0911043647) + Screenshot",
                photo_file_id=update.message.photo[-1].file_id,
            )
        else:
            AWAITING_RECEIPT.discard(uid)
            await context.bot.send_photo(
                chat_id=STAFF_GROUP_ID,
                photo=update.message.photo[-1].file_id,
                caption=f"🧾 Telebirr Receipt from {update.effective_user.full_name}",
            )
            await update.message.reply_text("✅ Telebirr receipt forwarded to staff!")


def build_sales_report():
    if not DAILY_SALES:
        return "📊 Daily Sales Report: No orders recorded yet today."
    rev = sum(s["total"] for s in DAILY_SALES)
    tb = sum(s["total"] for s in DAILY_SALES if "Telebirr" in s["pay"])
    lines = [f"📊 Daily Sales Report ({len(DAILY_SALES)} orders):\n"] + [
        f"• [{s['time']}] {s['user']} ({s['table']}): {s['total']} ETB [{s['pay']}]"
        for s in DAILY_SALES
    ] + [f"\n📱 Telebirr: {tb} ETB\n💵 Cash: {rev - tb} ETB\n💰 Total Revenue: {rev} ETB"]
    return "\n".join(lines)


def admin_keyboard(is_owner=False):
    status = "🟢 OPEN" if BOT_OPEN else "🔴 CLOSED"
    rows = [[
        InlineKeyboardButton("🟢 Open Bot", callback_data="adm_open"),
        InlineKeyboardButton("🔴 Close Bot", callback_data="adm_close"),
    ]]
    if is_owner:
        rows += [
            [InlineKeyboardButton("📊 Daily Sales Report", callback_data="adm_sales")],
            [InlineKeyboardButton("🗑️ Clear Today's Sales", callback_data="adm_clear_sales")],
        ]
    return InlineKeyboardMarkup(rows), f"⚙️ Msana Admin Control Panel\nCurrent Status: {status}"


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_staff_or_owner(update):
        return await update.message.reply_text("⛔ Staff/Admin only.")
    kb, txt = admin_keyboard(update.effective_user.id == OWNER_ID)
    await update.message.reply_text(txt, reply_markup=kb)


async def pause_bot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if not is_staff_or_owner(update):
        return
    BOT_OPEN = not BOT_OPEN
    await update.message.reply_text("🟢 Msana Bot is now OPEN!" if BOT_OPEN else "🔴 Msana Bot is now PAUSED!")


async def open_bot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if not is_staff_or_owner(update):
        return
    BOT_OPEN = True
    await update.message.reply_text("🟢 Msana Bot is now OPEN!")


async def close_bot_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    if not is_staff_or_owner(update):
        return
    BOT_OPEN = False
    await update.message.reply_text("🔴 Msana Bot is now CLOSED!")


async def sales_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return await update.message.reply_text("⛔ Owner only command.")
    await context.bot.send_message(chat_id=OWNER_ID, text=build_sales_report())


async def book_table(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = "📅 Table Reservation Request Sent!\nOur staff has been notified."
    await (
        update.message.reply_text(text, reply_markup=main_menu_keyboard())
        if update.message
        else update.callback_query.edit_message_text(text, reply_markup=main_menu_keyboard())
    )
    await context.bot.send_message(
        chat_id=STAFF_GROUP_ID,
        text=f"📅 Table Reservation Request from {user.full_name} (@{user.username or 'N/A'})",
    )


async def call_waiter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = "🔔 Waiter Called! Someone will be at your table right away."
    await (
        update.message.reply_text(text, reply_markup=main_menu_keyboard())
        if update.message
        else update.callback_query.edit_message_text(text, reply_markup=main_menu_keyboard())
    )
    await context.bot.send_message(
        chat_id=STAFF_GROUP_ID,
        text=f"🔔 Waiter Requested by {user.full_name} (@{user.username or 'N/A'})",
    )


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global BOT_OPEN
    q = update.callback_query
    uid = q.from_user.id
    chat_id = q.message.chat.id if q.message else None
    d = q.data

    if d == "show_menu":
        AWAITING_RECEIPT.discard(uid)
        AWAITING_NOTE.discard(uid)
        await q.answer()
        await show_menu(update, context)
    elif d in MENU:
        await q.answer()
        await show_category_items(q, d)
    elif d.startswith("add_"):
        item_id = d[4:]
        item = get_item(item_id)
        if item:
            USER_CARTS.setdefault(uid, {})[item_id] = USER_CARTS.get(uid, {}).get(item_id, 0) + 1
            await q.answer(f"✅ Added {item['name']}!")
    elif d == "view_cart":
        AWAITING_RECEIPT.discard(uid)
        AWAITING_NOTE.discard(uid)
        await q.answer()
        await view_cart(update, context)
    elif d == "clear_cart":
        AWAITING_RECEIPT.discard(uid)
        AWAITING_NOTE.discard(uid)
        USER_CARTS[uid] = {}
        USER_META.pop(uid, None)
        await q.answer("🗑️ Cart cleared!")
        await view_cart(update, context)
    elif d == "choose_table":
        await q.answer()
        await choose_table(q, context)
    elif d.startswith("tbl_"):
        USER_META.setdefault(uid, {})["table"] = d[4:]
        await q.answer()
        await ask_note_step(q, uid)
    elif d == "write_note":
        AWAITING_NOTE.add(uid)
        await q.answer()
        await q.edit_message_text("✍️ Type your last-minute message/note now:")
    elif d == "back_to_note":
        AWAITING_RECEIPT.discard(uid)
        await q.answer()
        await ask_note_step(q, uid)
    elif d == "choose_payment":
        AWAITING_NOTE.discard(uid)
        await q.answer()
        await choose_payment(q, context)
    elif d == "pay_telebirr":
        await q.answer()
        await show_telebirr_info(q, context)
    elif d == "submit_telebirr":
        await q.answer()
        await finalize_order(q, context, "📱 Telebirr (0911043647) - Confirmed")
    elif d == "pay_cash":
        await q.answer()
        await finalize_order(q, context, "💵 Cash / At Table")
    elif d in ("adm_open", "adm_close"):
        if chat_id != STAFF_GROUP_ID and uid != OWNER_ID:
            return await q.answer("⛔ Staff/Owner only!", show_alert=True)
        BOT_OPEN = d == "adm_open"
        await q.answer("Bot Opened!" if BOT_OPEN else "Bot Closed!")
        kb, txt = admin_keyboard(uid == OWNER_ID)
        try:
            await q.edit_message_text(txt, reply_markup=kb)
        except Exception:
            pass
    elif d == "adm_sales":
        if uid != OWNER_ID:
            return await q.answer("⛔ Owner only!", show_alert=True)
        await q.answer()
        await context.bot.send_message(chat_id=OWNER_ID, text=build_sales_report())
    elif d == "adm_clear_sales":
        if uid != OWNER_ID:
            return await q.answer("⛔ Owner only!", show_alert=True)
        DAILY_SALES.clear()
        save_json(SALES_FILE, DAILY_SALES)
        await q.answer("🗑️ Daily sales cleared!", show_alert=True)
    elif d.startswith("staff_ok_"):
        parts = d.split("_")
        cust_id = int(parts[2])
        order_id = parts[3] if len(parts) > 3 else ""
        oid, tbl = update_order_status(order_id, cust_id, "accepted", q.from_user.first_name)
        await q.answer("Order Confirmed!")
        ready_kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🍽️ Mark Order Ready", callback_data=f"staff_ready_{cust_id}_{oid}")
        ]])
        await q.edit_message_text(
            q.message.text + f"\n\n👨‍🍳 CONFIRMED BY {q.from_user.first_name} (Preparing...)",
            reply_markup=ready_kb,
        )
        cust_kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("📱 Open Confirmation in Mini App", web_app=WebAppInfo(url=miniapp_status_url(oid, "accepted", tbl)))
        ]]) if oid else None
        await context.bot.send_message(
            chat_id=cust_id,
            text=f"✅ Order Confirmed! Your order {oid or ''} has been received by Msana Restaurant and is now being prepared.",
            reply_markup=cust_kb,
        )
    elif d.startswith("staff_ready_"):
        parts = d.split("_")
        cust_id = int(parts[2])
        order_id = parts[3] if len(parts) > 3 else ""
        oid, tbl = update_order_status(order_id, cust_id, "ready", q.from_user.first_name)
        await q.answer("Marked as Ready!")
        await q.edit_message_text(
            q.message.text.replace("(Preparing...)", "") + f"\n🍽️ READY FOR PICKUP/SERVING (by {q.from_user.first_name})"
        )
        cust_kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("📱 Open Ready Status in Mini App", web_app=WebAppInfo(url=miniapp_status_url(oid, "ready", tbl)))
        ]]) if oid else None
        await context.bot.send_message(
            chat_id=cust_id,
            text=f"🍽️ Order Ready! Your Msana Restaurant order {oid or ''} is ready now. Enjoy your meal!",
            reply_markup=cust_kb,
        )
    elif d.startswith("staff_no_"):
        parts = d.split("_")
        cust_id = int(parts[2])
        order_id = parts[3] if len(parts) > 3 else ""
        oid, tbl = update_order_status(order_id, cust_id, "rejected", q.from_user.first_name)
        await q.answer("Order Rejected!")
        await q.edit_message_text(q.message.text + f"\n\n❌ REJECTED BY {q.from_user.first_name}")
        cust_kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("📱 View Status in Mini App", web_app=WebAppInfo(url=miniapp_status_url(oid, "rejected", tbl)))
        ]]) if oid else None
        await context.bot.send_message(
            chat_id=cust_id,
            text=f"❌ Sorry, your order {oid or ''} could not be accepted right now. Please contact our staff or call a waiter.",
            reply_markup=cust_kb,
        )
    elif d == "reserve_table":
        await q.answer()
        await book_table(update, context)
    elif d == "call_waiter":
        await q.answer()
        await call_waiter(update, context)


def main():
    print("Starting Msana restaurant bot...")
    app = Application.builder().token(TOKEN).connect_timeout(30).read_timeout(30).build()
    commands = [
        ("start", start),
        ("menu", show_menu),
        ("cart", view_cart),
        ("reserve", book_table),
        ("waiter", call_waiter),
        ("admin", admin_panel),
        ("pause", pause_bot_cmd),
        ("open", open_bot_cmd),
        ("close", close_bot_cmd),
        ("sales", sales_cmd),
    ]
    for cmd, fn in commands:
        app.add_handler(CommandHandler(cmd, fn))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, webapp_data_handler))
    app.add_handler(MessageHandler(filters.PHOTO & filters.ChatType.PRIVATE, photo_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, text_handler))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
