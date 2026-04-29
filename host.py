import telebot
from telebot import types
import os
import json
import uuid
from datetime import datetime
import openpyxl
from io import BytesIO

# --- কনফিগারেশন ---
API_TOKEN = '8694275377:AAFK4PSwQkrrdMzSmhrmEYiEicK6m2UyHHQ'
ADMIN_ID = 6053411200
CHANNELS = [
    {"id": "-1003800642288", "link": "https://t.me/virtual_market1472"},
    {"id": "-1003798562939", "link": "https://t.me/SmartEarnOfficail"}
]
LOG_CHANNEL_ID = "-1003798562939"
SUPPORT_USERNAME = "relax1472"
BOT_USERNAME = "Ig_Cokies_bot"

bot = telebot.TeleBot(API_TOKEN)
DB_FILE = "users_db.json"
STOCK_DIR = "stocks"

if not os.path.exists(STOCK_DIR):
    os.makedirs(STOCK_DIR)

# --- ডাটাবেস ফাংশন ---
def load_db():
    default = {"users": {}, "products": {"Facebook": 8, "Gmail": 20, "Instagram": 10}, "settings": {"refer_bonus": 2}, "banned_users": []}
    if not os.path.exists(DB_FILE): return default
    with open(DB_FILE, "r") as f:
        try:
            data = json.load(f)
            if "banned_users" not in data: data["banned_users"] = []
            return data
        except: return default

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)

def is_subscribed(uid):
    for channel in CHANNELS:
        try:
            status = bot.get_chat_member(channel['id'], uid).status
            if status in ['left', 'kicked']: return False
        except: return False
    return True

def get_join_markup():
    markup = types.InlineKeyboardMarkup()
    for ch in CHANNELS:
        markup.add(types.InlineKeyboardButton("📢 Join Channel", url=ch['link']))
    markup.add(types.InlineKeyboardButton("✅ Joined / Check", callback_data="check_join"))
    return markup

def get_stock_count(p_name):
    path = os.path.join(STOCK_DIR, f"{p_name}.xlsx")
    if not os.path.exists(path): return 0
    try:
        wb = openpyxl.load_workbook(path, read_only=True)
        return sum(1 for row in wb.active.iter_rows(values_only=True) if any(row))
    except: return 0

def get_main_menu(uid):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add("🛒 Shop Now", "💰 Deposit")
    markup.add("👤 Balance", "📜 My Orders")
    markup.add("👥 Refer & Earn", "📞 Support")
    if int(uid) == ADMIN_ID: markup.add("⚙️ Admin Panel")
    return markup

# --- কমান্ড হ্যান্ডলার ---
@bot.message_handler(commands=['start'])
def start(message):
    uid = str(message.chat.id); db = load_db()
    if uid in db["banned_users"]:
        return bot.send_message(uid, "❌ আপনি ব্যানড!")
    if not is_subscribed(uid):
        return bot.send_message(uid, "⚠️ আগে জয়েন করুন:", reply_markup=get_join_markup())

    if uid not in db["users"]:
        args = message.text.split()
        ref_by = args[1] if len(args) > 1 else None
        db["users"][uid] = {"balance": 0, "refer_count": 0, "orders": [], "referred_by": ref_by}

        if ref_by and ref_by in db["users"] and ref_by != uid:
            bonus = db["settings"].get("refer_bonus", 2)
            db["users"][ref_by]["balance"] += bonus
            db["users"][ref_by]["refer_count"] += 1
            try: bot.send_message(ref_by, f"🎉 আপনার রেফারেল লিংকে একজন জয়েন করায় {bonus} TK বোনাস পেয়েছেন!")
            except: pass
        save_db(db)

    bot.send_message(uid, "🏠 স্বাগতম!", reply_markup=get_main_menu(uid))

# --- টেক্সট হ্যান্ডলার ---
@bot.message_handler(func=lambda m: True)
def handle_text(message):
    uid = str(message.chat.id); text = message.text; db = load_db()
    if uid in db["banned_users"]: return
    if not is_subscribed(uid): return start(message)

    if text == "🛒 Shop Now":
        kb = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
        kb.add(*list(db["products"].keys()), "🔙 Back")
        bot.send_message(uid, "🛍 একটি প্রোডাক্ট সিলেক্ট করুন:", reply_markup=kb)

    elif text in db["products"]:
        p_name = text; price = db["products"][p_name]
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, f"📦 **{p_name}**\n 💵 মূল্য: {price} TK\n📊 স্টক: {get_stock_count(p_name)} টি\n\n🔢 পরিমাণ লিখুন (সংখ্যা):", parse_mode="Markdown", reply_markup=kb)
        bot.register_next_step_handler(msg, lambda m: process_purchase(m, p_name))

    elif text == "📜 My Orders":
        orders = db["users"].get(uid, {}).get("orders", [])
        if not orders: return bot.send_message(uid, "❌ কোনো অর্ডার হিস্টরি নেই।")
        res = "📂 **আপনার শেষ ৫টি অর্ডার:**\n\n"
        for o in orders[-5:]:
            res += f"🔹 `{o['id']}`\n📦 {o['p_name']} | {o['qty']}টি | {o['total']} TK\n📅 {o['date']}\n\n"
        bot.send_message(uid, res, parse_mode="Markdown")

    elif text == "👤 Balance":
        bal = db["users"].get(uid, {}).get("balance", 0)
        bot.send_message(uid, f"👤 আইডি: `{uid}`\n💳 ব্যালেন্স: `{bal} TK`", parse_mode="Markdown")

    elif text == "📞 Support":
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💬 Contact Admin", url=f"https://t.me/{SUPPORT_USERNAME}"))
        bot.send_message(uid, "যেকোনো সমস্যায় এডমিনের সাথে যোগাযোগ করুন:", reply_markup=kb)

    elif text == "👥 Refer & Earn":
        link = f"https://t.me/{BOT_USERNAME}?start={uid}"
        bonus = db["settings"].get("refer_bonus", 2)
        count = db["users"].get(uid, {}).get("refer_count", 0)
        bot.send_message(uid, f"👥 **রেফারেল লিংক:**\n`{link}`\n\n💰 প্রতি সফল রেফারে পাবেন: {bonus} TK\n📊 আপনার মোট রেফার: {count} জন", parse_mode="Markdown")

    elif text == "💰 Deposit":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "বিকাশ:01961167208\nনগদ :01961167208\nBinance: 761945447\n🏦 টাকা পাঠিয়ে কত টাকা পাঠিয়েছেন সেই পরিমাণ লিখুন:", reply_markup=kb)
        bot.register_next_step_handler(msg, deposit_step)

    elif text == "⚙️ Admin Panel" and int(uid) == ADMIN_ID:
        show_admin_panel(uid)

    elif text == "🔙 Back":
        bot.send_message(uid, "🏠 মেইন মেনু", reply_markup=get_main_menu(uid))

# --- এডমিন প্যানেল ---
def show_admin_panel(uid):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("📤 স্টক আপলোড", callback_data="ad_up"),
        types.InlineKeyboardButton("📊 স্টক দেখুন", callback_data="ad_view"),
        types.InlineKeyboardButton("🗑 স্টক ডিলিট", callback_data="ad_del"),
        types.InlineKeyboardButton("🔍 Order Search", callback_data="ad_search"),
        types.InlineKeyboardButton("👤 User Info", callback_data="ad_user_info"),
        types.InlineKeyboardButton("💰 ব্যালেন্স এডিট", callback_data="ad_bal"),
        types.InlineKeyboardButton("🏷 প্রাইজ এডিট", callback_data="ad_price"),
        types.InlineKeyboardButton("🚫 ইউজার ব্যান", callback_data="ad_ban"),
        types.InlineKeyboardButton("✅ ইউজার আনব্যান", callback_data="ad_unban"),
        types.InlineKeyboardButton("📢 ব্রডকাস্ট", callback_data="ad_bc")
    )
    bot.send_message(uid, "🛠 **Admin Panel**", reply_markup=kb)

# --- কলব্যাক ---
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    uid = str(call.message.chat.id); db = load_db()
    if call.data == "check_join":
        if is_subscribed(uid):
            bot.delete_message(uid, call.message.message_id)
            start(call.message)
        else: bot.answer_callback_query(call.id, "❌ আগে জয়েন করুন!", show_alert=True)

    if int(uid) != ADMIN_ID: return

    if call.data == "ad_search":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "🔍 অর্ডারের আইডি দিন (যেমন: ORD-XXXXXX):", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_search_order_logic)

    elif call.data == "ad_user_info":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "👤 তথ্য দেখতে ইউজারের ID দিন:", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_user_info_logic)

    elif call.data == "ad_up":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add(*list(db["products"].keys()), "🔙 Back")
        msg = bot.send_message(uid, "📤 কোন প্রোডাক্টের স্টক ফাইল (.xlsx) আপলোড করবেন?", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_upload_step1)

    elif call.data == "ad_del":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add(*list(db["products"].keys()), "🔙 Back")
        msg = bot.send_message(uid, "🗑 কোন প্রোডাক্টের স্টক ফাইলটি ডিলিট করতে চান?", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_delete_stock_logic)

    elif call.data == "ad_unban":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "✅ আনব্যান করতে ইউজারের ID দিন:", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_unban_logic)

    elif call.data == "ad_ban":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "🚫 ব্যান করতে ইউজারের ID দিন:", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_ban_logic)

    elif call.data == "ad_bal":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "📝 ইউজারের ID দিন:", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_bal_step1)

    elif call.data == "ad_bc":
        cancel_kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add("🔙 Back")
        msg = bot.send_message(uid, "📢 ব্রডকাস্ট মেসেজ লিখুন:", reply_markup=cancel_kb)
        bot.register_next_step_handler(msg, admin_bc_logic)

    elif call.data == "ad_price":
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True).add(*list(db["products"].keys()), "🔙 Back")
        msg = bot.send_message(uid, "🏷 প্রোডাক্ট সিলেক্ট করুন:", reply_markup=kb)
        bot.register_next_step_handler(msg, admin_price_step1)

    elif call.data == "ad_view":
        res = "📊 বর্তমান স্টক:\n\n"
        for p in db["products"]: res += f"🔹 {p}: {get_stock_count(p)} টি\n"
        bot.send_message(uid, res)

    elif call.data.startswith("app_"):
        _, amt, t_id = call.data.split("_")
        db["users"][t_id]["balance"] += int(amt); save_db(db)
        bot.send_message(t_id, f"✅ আপনার {amt} TK ডিপোজিট সফল হয়েছে!")
        bot.edit_message_text(f"✅ Approved {amt} TK for {t_id}", uid, call.message.message_id)

# --- ইউজার ইনফো লজিক ---
def admin_user_info_logic(message):
    target = message.text.strip(); db = load_db()
    if target == "🔙 Back": return start(message)
    if target in db["users"]:
        u = db["users"][target]
        info = (f"👤 **ইউজার ইনফরমেশন**\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"🆔 আইডি: `{target}`\n"
                f"💰 ব্যালেন্স: {u['balance']} TK\n"
                f"👥 মোট রেফার: {u.get('refer_count', 0)} জন\n"
                f"📦 মোট অর্ডার: {len(u.get('orders', []))} টি\n"
                f"━━━━━━━━━━━━━━━━━━")
        bot.send_message(ADMIN_ID, info, parse_mode="Markdown", reply_markup=get_main_menu(ADMIN_ID))
    else: bot.send_message(ADMIN_ID, "❌ ইউজার খুঁজে পাওয়া যায়নি।", reply_markup=get_main_menu(ADMIN_ID))

# --- অর্ডার সার্চ লজিক ---
def admin_search_order_logic(message):
    oid = message.text.strip().upper(); db = load_db(); found = False
    if oid == "🔙 BACK": return start(message)
    for user_id in db.get("users", {}):
        for order in db["users"][user_id].get("orders", []):
            if str(order.get("id")).upper() == oid:
                found = True
                details = (f"✅ **অর্ডার ডিটেইলস**\n"
                           f"🆔 অর্ডার আইডি: `{order['id']}`\n"
                           f"👤 কাস্টমার আইডি: `{user_id}`\n"
                           f"📦 প্রোডাক্ট: {order['p_name']}\n"
                           f"🔢 পরিমাণ: {order['qty']} টি\n"
                           f"💰 মোট মূল্য: {order['total']} TK\n"
                           f"📅 সময়: {order['date']}")
                bot.send_message(ADMIN_ID, details, parse_mode="Markdown", reply_markup=get_main_menu(ADMIN_ID))
                break
        if found: break
    if not found: bot.send_message(ADMIN_ID, "❌ অর্ডার পাওয়া যায়নি।", reply_markup=get_main_menu(ADMIN_ID))

# --- পারচেস লজিক ---
def process_purchase(message, p_name):
    uid = str(message.chat.id); db = load_db()
    if message.text == "🔙 Back": return start(message)
    if not message.text.isdigit(): return bot.send_message(uid, "❌ সংখ্যা দিন।", reply_markup=get_main_menu(uid))
    qty = int(message.text)
    if qty <= 0: return bot.send_message(uid, "❌ কমপক্ষে ১টি অর্ডার করুন।", reply_markup=get_main_menu(uid))
    
    price_per_unit = db["products"][p_name]
    total = price_per_unit * qty
    current_time = datetime.now().strftime("%d/%m/%y %I:%M %p")

    if db["users"][uid]["balance"] < total: return bot.send_message(uid, f"❌ পর্যাপ্ত ব্যালেন্স নেই। প্রয়োজন {total} TK।", reply_markup=get_main_menu(uid))
    if get_stock_count(p_name) < qty: return bot.send_message(uid, "❌ পর্যাপ্ত স্টক নেই।", reply_markup=get_main_menu(uid))

    try:
        path = os.path.join(STOCK_DIR, f"{p_name}.xlsx")
        wb = openpyxl.load_workbook(path); sheet = wb.active
        out_wb = openpyxl.Workbook(); osheet = out_wb.active
        for _ in range(qty):
            osheet.append([cell.value for cell in sheet[1]]); sheet.delete_rows(1)
        wb.save(path)

        oid = f"ORD-{uuid.uuid4().hex[:6].upper()}"
        stream = BytesIO(); out_wb.save(stream); stream.seek(0); stream.name = f"{p_name}_{oid}.xlsx"

        db["users"][uid]["balance"] -= total
        db["users"][uid]["orders"].append({"id": oid, "p_name": p_name, "qty": qty, "total": total, "date": current_time})
        save_db(db)

        success_msg = (f"✅ **ক্রয় সফল হয়েছে!**\n"
                       f"━━━━━━━━━━━━━━━━━━\n"
                       f"🆔 আইডি: `{oid}`\n"
                       f"📦 প্রোডাক্ট: **{p_name}**\n"
                       f"💰 দাম: {total} TK\n"
                       f"⏰ সময়: {current_time}\n"
                       f"━━━━━━━━━━━━━━━━━━")
        bot.send_message(uid, success_msg, parse_mode="Markdown", reply_markup=get_main_menu(uid))
        bot.send_document(uid, stream, caption=f"📄 {p_name} Stock File\n📅 Date: {current_time}")

        log_msg = (f"🛒 **নতুন অর্ডার !**\n\n👤 ইউজার: `{uid}`\n📦 প্রোডাক্ট: {p_name}\n🔢 পরিমাণ: {qty} টি\n💰 মূল্য: {total} TK\n🆔 অর্ডার আইডি: `{oid}`")
        bot.send_message(LOG_CHANNEL_ID, log_msg, parse_mode="Markdown")

    except Exception as e: 
        bot.send_message(uid, "⚠️ ফাইল প্রসেসিং এ সমস্যা হয়েছে।", reply_markup=get_main_menu(uid))

# --- অ্যাডমিন ফাংশনসমূহ ---
def admin_upload_step1(message):
    p_name = message.text
    if p_name == "🔙 Back": return start(message)
    if p_name in load_db()["products"]:
        msg = bot.send_message(ADMIN_ID, f"📎 এখন `{p_name}` এর Excel ফাইলটি পাঠান:", reply_markup=types.ReplyKeyboardRemove())
        bot.register_next_step_handler(msg, lambda m: admin_save_stock_file(m, p_name))

def admin_save_stock_file(message, p_name):
    if message.content_type == 'document' and message.document.file_name.endswith('.xlsx'):
        file_info = bot.get_file(message.document.file_id)
        downloaded = bot.download_file(file_info.file_path)
        with open(os.path.join(STOCK_DIR, f"{p_name}.xlsx"), 'wb') as f: f.write(downloaded)
        bot.send_message(ADMIN_ID, f"✅ `{p_name}` স্টক আপডেট সফল!", reply_markup=get_main_menu(ADMIN_ID))
    else: bot.send_message(ADMIN_ID, "❌ শুধু .xlsx ফাইল দিন।", reply_markup=get_main_menu(ADMIN_ID))

def admin_delete_stock_logic(message):
    p_name = message.text
    if p_name == "🔙 Back": return start(message)
    db = load_db()
    if p_name in db["products"]:
        path = os.path.join(STOCK_DIR, f"{p_name}.xlsx")
        if os.path.exists(path):
            os.remove(path)
            bot.send_message(ADMIN_ID, f"✅ `{p_name}` এর স্টক ডিলিট হয়েছে।", reply_markup=get_main_menu(ADMIN_ID))
        else: bot.send_message(ADMIN_ID, "❌ ফাইল পাওয়া যায়নি।", reply_markup=get_main_menu(ADMIN_ID))

def admin_bal_step1(message):
    target = message.text.strip(); db = load_db()
    if target == "🔙 Back": return start(message)
    if target in db["users"]:
        msg = bot.send_message(ADMIN_ID, f"ব্যালেন্স কত করবেন? (+50, -20 বা 100):")
        bot.register_next_step_handler(msg, lambda m: admin_bal_final(m, target))
    else: bot.send_message(ADMIN_ID, "❌ ইউজার খুঁজে পাওয়া যায়নি।")

def admin_bal_final(message, target):
    if message.text == "🔙 Back": return start(message)
    db = load_db(); val = message.text
    try:
        if val.startswith('+'): db["users"][target]["balance"] += int(val[1:])
        elif val.startswith('-'): db["users"][target]["balance"] -= int(val[1:])
        else: db["users"][target]["balance"] = int(val)
        save_db(db); bot.send_message(ADMIN_ID, "✅ আপডেট সফল!", reply_markup=get_main_menu(ADMIN_ID))
        bot.send_message(target, f"🔔 ব্যালেন্স আপডেট হয়েছে: {db['users'][target]['balance']} TK")
    except: bot.send_message(ADMIN_ID, "❌ ভুল ইনপুট।")

def admin_unban_logic(message):
    target = message.text.strip(); db = load_db()
    if target == "🔙 Back": return start(message)
    if target in db["banned_users"]:
        db["banned_users"].remove(target); save_db(db)
        bot.send_message(ADMIN_ID, f"✅ ইউজার `{target}` আনব্যানড।", reply_markup=get_main_menu(ADMIN_ID))
    else: bot.send_message(ADMIN_ID, "❌ আইডিটি ব্যান লিস্টে নেই।")

def admin_ban_logic(message):
    target = message.text.strip(); db = load_db()
    if target == "🔙 Back": return start(message)
    if target not in db["banned_users"]:
        db["banned_users"].append(target); save_db(db)
        bot.send_message(ADMIN_ID, f"🚫 ইউজার `{target}` ব্যানড।", reply_markup=get_main_menu(ADMIN_ID))

def admin_bc_logic(message):
    if message.text == "🔙 Back": return start(message)
    db = load_db(); count = 0
    for u in db["users"]:
        try: bot.send_message(u, f"📢 **নোটিশ:**\n\n{message.text}", parse_mode="Markdown"); count += 1
        except: continue
    bot.send_message(ADMIN_ID, f"✅ {count} জনকে পাঠানো হয়েছে।", reply_markup=get_main_menu(ADMIN_ID))

def admin_price_step1(message):
    p_name = message.text
    if p_name == "🔙 Back": return start(message)
    msg = bot.send_message(ADMIN_ID, f"💰 `{p_name}` এর নতুন দাম দিন:")
    bot.register_next_step_handler(msg, lambda m: admin_price_final(m, p_name))

def admin_price_final(message, p_name):
    if message.text == "🔙 Back": return start(message)
    if not message.text.isdigit(): return bot.send_message(ADMIN_ID, "❌ শুধু সংখ্যা দিন।")
    db = load_db(); db["products"][p_name] = int(message.text); save_db(db)
    bot.send_message(ADMIN_ID, "✅ দাম আপডেট হয়েছে।", reply_markup=get_main_menu(ADMIN_ID))

def deposit_step(message):
    if message.text == "🔙 Back": return start(message)
    if not message.text.isdigit(): return bot.send_message(message.chat.id, "❌ শুধু সংখ্যা লিখুন।")
    amt = message.text
    msg = bot.send_message(message.chat.id, "📝 এখন ট্রানজেকশন আইডি (TrxID) দিন:")
    bot.register_next_step_handler(msg, lambda m: deposit_final(m, amt))

def deposit_final(message, amt):
    if message.text == "🔙 Back": return start(message)
    uid = str(message.chat.id)
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✅ Approve", callback_data=f"app_{amt}_{uid}"))
    bot.send_message(ADMIN_ID, f"💰 **ডিপোজিট রিকোয়েস্ট!**\nUser: `{uid}`\nAmount: {amt} TK\nTrx: {message.text}", reply_markup=kb)
    bot.send_message(uid, "⌛ রিকোয়েস্ট পাঠানো হয়েছে। এডমিন চেক করে এপ্রুভ করবে।", reply_markup=get_main_menu(uid))

print("বট সফলভাবে চালু হয়েছে...")
bot.infinity_polling()