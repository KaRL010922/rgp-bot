import asyncio
import html
import os
import random
import sqlite3
import time
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandObject
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.exceptions import TelegramBadRequest

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

DB_NAME = "game.db"
MAX_ENERGY = 10
ENERGY_REGEN_SECONDS = 300
DAILY_COOLDOWN = 86400

ACTIVE_BATTLES = {}
LAST_CLICK = {}

IMAGES = {
    "main": "https://unsplash.com",
    "forest": "https://unsplash.com",
    "desert": "https://unsplash.com",
    "dungeon": "https://unsplash.com",
    "end": "https://unsplash.com",
    "arena": "https://unsplash.com",
}

SWORDS = [
    {"name": "👊 Кулаки", "dmg": 0, "price": 0},
    {"name": "🪵 Деревянный меч", "dmg": 4, "price": 30},
    {"name": "🪨 Каменный меч", "dmg": 9, "price": 80},
    {"name": "⛓️ Железный меч", "dmg": 16, "price": 180},
    {"name": "🌟 Золотой меч", "dmg": 24, "price": 320},
    {"name": "💎 Алмазный меч", "dmg": 35, "price": 550},
    {"name": "🔥 Незеритовый меч", "dmg": 50, "price": 900},
]

ARMORS = [
    {"name": "👕 Обычная рубаха", "def": 0, "price": 0},
    {"name": "🧥 Кожаная броня", "def": 2, "price": 35},
    {"name": "🔗 Кольчужная броня", "def": 5, "price": 90},
    {"name": "🛡️ Железная броня", "def": 9, "price": 200},
    {"name": "👑 Золотая броня", "def": 14, "price": 350},
    {"name": "💠 Алмазная броня", "def": 21, "price": 600},
    {"name": "🌋 Незеритовая броня", "def": 30, "price": 1000},
]

ENCHANTS = {
    "none": {"name": "Без чар", "desc": "Обычное оружие"},
    "sharpness": {"name": "⚔️ Острота II", "desc": "+25% к итоговому урону"},
    "vampirism": {"name": "🧛 Вампиризм", "desc": "Лечит 20% от нанесённого урона"},
    "fire": {"name": "🔥 Заговор огня", "desc": "+6 чистого урона огнём каждый ход"},
    "looting": {"name": "💰 Добыча II", "desc": "+35% золота за победу над врагами"},
}

PETS = {
    "none": {"name": "Нет питомца", "price": 0, "desc": "Приручи верного спутника."},
    "wolf": {"name": "🐺 Лютоволк", "price": 180, "desc": "Кусает врага на 6–10 урона каждый ход."},
    "phoenix": {"name": "🔥 Феникс", "price": 380, "desc": "Лечит тебя на +8 ❤️ и бьёт врага на 5 каждый ход."},
    "golem": {"name": "🗿 Железный Голем", "price": 650, "desc": "Даёт +5 🛡️ защиты и бьёт на 12–16 урона."},
}

TITLES = {
    "novice": {"name": "Новичок", "desc": "Начало великого пути", "reward": 0},
    "hunter": {"name": "Охотник", "desc": "Победить 15 врагов", "reward": 100},
    "gladiator": {"name": "Гладиатор", "desc": "Победить 3 раза на PvP-Арене", "reward": 150},
    "smith": {"name": "Мастер клинка", "desc": "Заточить меч до +3", "reward": 200},
    "dragonslayer": {"name": "Драконоборец", "desc": "Одолеть всех 4 боссов мира", "reward": 500},
}

LOCATIONS = {
    "forest": {
        "name": "🌲 Тёмный лес",
        "min_lvl": 1,
        "desc": "Тихая чаща для начинающих искателей приключений.",
        "monsters": [
            {"name": "🟢 Лесной слизень", "hp": 25, "dmg": 5, "gold": 14, "exp": 16},
            {"name": "🐺 Дикий волк", "hp": 38, "dmg": 7, "gold": 20, "exp": 24},
        ],
        "boss": {
            "name": "🌳 Древний Энт", "hp": 115, "dmg": 14, "gold": 150, "exp": 100,
            "bonus_hp": 15, "bonus_dmg": 2,
            "reward_text": "+15 ❤️ к макс. здоровью и +2 ⚔️ к атаке навсегда!"
        }
    },
    "desert": {
        "name": "🏜️ Знойная пустыня",
        "min_lvl": 2,
        "desc": "Раскалённые барханы, полные ядовитых тварей.",
        "monsters": [
            {"name": "🦂 Гигантский скорпион", "hp": 55, "dmg": 11, "gold": 32, "exp": 40},
            {"name": "🧟 Проклятая мумия", "hp": 70, "dmg": 14, "gold": 45, "exp": 52},
        ],
        "boss": {
            "name": "👑 Фараон Скорпионов", "hp": 210, "dmg": 23, "gold": 350, "exp": 220,
            "bonus_hp": 25, "bonus_dmg": 4,
            "reward_text": "+25 ❤️ к макс. здоровью и +4 ⚔️ к атаке навсегда!"
        }
    },
    "dungeon": {
        "name": "⛏️ Заброшенные подземелья",
        "min_lvl": 4,
        "desc": "Глубокие шахты, где скрываются тролли и тёмные маги.",
        "monsters": [
            {"name": "🧌 Пещерный тролль", "hp": 100, "dmg": 20, "gold": 68, "exp": 85},
            {"name": "🧙‍♂️ Тёмный некромант", "hp": 120, "dmg": 25, "gold": 90, "exp": 110},
        ],
        "boss": {
            "name": "👹 Король Гоблинов", "hp": 350, "dmg": 35, "gold": 750, "exp": 450,
            "bonus_hp": 40, "bonus_dmg": 7,
            "reward_text": "+40 ❤️ к макс. здоровью и +7 ⚔️ к атаке навсегда!"
        }
    },
    "end": {
        "name": "🌋 Край Иссушения",
        "min_lvl": 7,
        "desc": "Мрачное измерение за гранью мира.",
        "monsters": [
            {"name": "👾 Эндермен", "hp": 165, "dmg": 33, "gold": 135, "exp": 165},
            {"name": "🔥 Адский ифрит", "hp": 195, "dmg": 39, "gold": 170, "exp": 210},
        ],
        "boss": {
            "name": "🐉 Древний Дракон Края", "hp": 620, "dmg": 54, "gold": 1500, "exp": 1000,
            "bonus_hp": 80, "bonus_dmg": 15,
            "reward_text": "+80 ❤️ к макс. здоровью и +15 ⚔️ к атаке навсегда!"
        }
    }
}
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY, name TEXT, lvl INTEGER, exp INTEGER,
                hp INTEGER, max_hp INTEGER, base_dmg INTEGER, gold INTEGER,
                sword_lvl INTEGER, armor_lvl INTEGER, energy INTEGER,
                last_energy_time REAL, last_daily_time REAL, current_loc TEXT,
                defeated_bosses TEXT
            )
        """)
        new_cols = [
            ("sword_plus", "INTEGER DEFAULT 0"), ("armor_plus", "INTEGER DEFAULT 0"),
            ("enchant", "TEXT DEFAULT 'none'"), ("daily_streak", "INTEGER DEFAULT 0"),
            ("referrals", "INTEGER DEFAULT 0"), ("referred_by", "INTEGER DEFAULT 0"),
            ("pvp_wins", "INTEGER DEFAULT 0"), ("pet", "TEXT DEFAULT 'none'"),
            ("owned_pets", "TEXT DEFAULT ''"), ("mob_kills", "INTEGER DEFAULT 0"),
            ("active_title", "TEXT DEFAULT 'novice'"), ("unlocked_titles", "TEXT DEFAULT 'novice'"),
        ]
        for col_name, col_type in new_cols:
            try:
                conn.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}")
            except sqlite3.OperationalError:
                pass

def is_spamming(user_id: int, cooldown: float = 0.4) -> bool:
    now = time.time()
    if now - LAST_CLICK.get(user_id, 0) < cooldown:
        return True
    LAST_CLICK[user_id] = now
    return False

def make_hp_bar(cur: int, total: int, length: int = 8) -> str:
    ratio = max(0.0, min(1.0, cur / max(1, total)))
    filled = round(ratio * length)
    icon = "🟩" if ratio > 0.5 else ("🟨" if ratio > 0.25 else "🟥")
    return (icon * filled) + ("⬜" * (length - filled))

def make_exp_bar(cur: int, total: int, length: int = 8) -> str:
    ratio = max(0.0, min(1.0, cur / max(1, total)))
    filled = round(ratio * length)
    return ("🟦" * filled) + ("⬜" * (length - filled))

def make_energy_bar(cur: int, total: int = MAX_ENERGY) -> str:
    return ("⚡" * cur) + ("⚫" * (total - cur))

async def render_screen(message: types.Message, text: str, reply_markup=None, photo_url: str = None):
    try:
        if photo_url:
            if message.photo:
                media = types.InputMediaPhoto(media=photo_url, caption=text, parse_mode="HTML")
                await message.edit_media(media=media, reply_markup=reply_markup)
            else:
                await message.answer_photo(photo=photo_url, caption=text, reply_markup=reply_markup, parse_mode="HTML")
                try:
                    await message.delete()
                except TelegramBadRequest:
                    pass
        else:
            if message.photo:
                await message.edit_caption(caption=text, reply_markup=reply_markup, parse_mode="HTML")
            else:
                await message.edit_text(text=text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramBadRequest:
        try:
            if message.photo:
                await message.edit_caption(caption=text, reply_markup=reply_markup, parse_mode="HTML")
            else:
                await message.edit_text(text=text, reply_markup=reply_markup, parse_mode="HTML")
        except TelegramBadRequest:
            pass

def update_user_energy(user: dict) -> dict:
    now = time.time()
    if user["energy"] >= MAX_ENERGY:
        user["last_energy_time"] = now
        return user
    elapsed = now - user["last_energy_time"]
    gained = int(elapsed // ENERGY_REGEN_SECONDS)
    if gained > 0:
        user["energy"] = min(MAX_ENERGY, user["energy"] + gained)
        if user["energy"] == MAX_ENERGY:
            user["last_energy_time"] = now
        else:
            user["last_energy_time"] += gained * ENERGY_REGEN_SECONDS
        save_user(user)
    return user

def get_user(user_id: int, name: str = "Герой") -> dict:
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        if row:
            user = dict(row)
            defaults = {
                "sword_plus": 0, "armor_plus": 0, "enchant": "none",
                "daily_streak": 0, "referrals": 0, "referred_by": 0,
                "pvp_wins": 0, "pet": "none", "owned_pets": "",
                "mob_kills": 0, "active_title": "novice", "unlocked_titles": "novice"
            }
            for k, v in defaults.items():
                if user.get(k) is None:
                    user[k] = v
            return update_user_energy(user)

        now = time.time()
        new_user = {
            "user_id": user_id, "name": name, "lvl": 1, "exp": 0,
            "hp": 100, "max_hp": 100, "base_dmg": 8, "gold": 50,
            "sword_lvl": 0, "armor_lvl": 0, "energy": MAX_ENERGY,
            "last_energy_time": now, "last_daily_time": 0.0,
            "current_loc": "forest", "defeated_bosses": "",
            "sword_plus": 0, "armor_plus": 0, "enchant": "none",
            "daily_streak": 0, "referrals": 0, "referred_by": 0,
            "pvp_wins": 0, "pet": "none", "owned_pets": "",
            "mob_kills": 0, "active_title": "novice", "unlocked_titles": "novice",
        }
        save_user(new_user)
        return new_user

def save_user(user: dict):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT OR REPLACE INTO users (
                user_id, name, lvl, exp, hp, max_hp, base_dmg, gold,
                sword_lvl, armor_lvl, energy, last_energy_time, last_daily_time,
                current_loc, defeated_bosses, sword_plus, armor_plus, enchant,
                daily_streak, referrals, referred_by, pvp_wins,
                pet, owned_pets, mob_kills, active_title, unlocked_titles
            ) VALUES (
                :user_id, :name, :lvl, :exp, :hp, :max_hp, :base_dmg, :gold,
                :sword_lvl, :armor_lvl, :energy, :last_energy_time, :last_daily_time,
                :current_loc, :defeated_bosses, :sword_plus, :armor_plus, :enchant,
                :daily_streak, :referrals, :referred_by, :pvp_wins,
                :pet, :owned_pets, :mob_kills, :active_title, :unlocked_titles
            )
        """, user)

def get_total_dmg(user: dict) -> int:
    raw = user["base_dmg"] + SWORDS[user["sword_lvl"]]["dmg"] + (user.get("sword_plus", 0) * 2)
    if user.get("enchant") == "sharpness":
        raw = int(raw * 1.25)
    return raw

def get_total_def(user: dict) -> int:
    bonus = 5 if user.get("pet") == "golem" else 0
    return ARMORS[user["armor_lvl"]]["def"] + (user.get("armor_plus", 0) * 2) + bonus

def check_achievements(user: dict) -> str:
    unlocked = set([t for t in user.get("unlocked_titles", "novice").split(",") if t])
    bosses_count = len([b for b in user.get("defeated_bosses", "").split(",") if b])
    msg = ""
    checks = [
        ("hunter", user.get("mob_kills", 0) >= 15),
        ("gladiator", user.get("pvp_wins", 0) >= 3),
        ("smith", user.get("sword_plus", 0) >= 3),
        ("dragonslayer", bosses_count >= len(LOCATIONS)),
    ]
    for tid, cond in checks:
        if cond and tid not in unlocked:
            unlocked.add(tid)
            user["active_title"] = tid
            reward = TITLES[tid]["reward"]
            user["gold"] += reward
            msg += f"\n🏅 <b>НОВЫЙ ТИТУЛ: [{TITLES[tid]['name']}]</b> (+{reward} 💰)!\n"
    user["unlocked_titles"] = ",".join(unlocked)
    return msg

def format_profile(user: dict) -> str:
    need_exp = user["lvl"] * 50
    sword = SWORDS[user["sword_lvl"]]
    armor = ARMORS[user["armor_lvl"]]
    s_plus = f" +{user['sword_plus']}" if user.get("sword_plus", 0) > 0 else ""
    a_plus = f" +{user['armor_plus']}" if user.get("armor_plus", 0) > 0 else ""
    ench = ENCHANTS.get(user.get("enchant", "none"), ENCHANTS["none"])
    pet = PETS.get(user.get("pet", "none"), PETS["none"])
    title_name = TITLES.get(user.get("active_title", "novice"), TITLES["novice"])["name"]
    loc = LOCATIONS.get(user["current_loc"], LOCATIONS["forest"])
    bosses_count = len([b for b in user["defeated_bosses"].split(",") if b])
    safe_name = html.escape(user["name"])

    if user["energy"] < MAX_ENERGY:
        rem = max(0, int(ENERGY_REGEN_SECONDS - (time.time() - user["last_energy_time"])))
        mins, secs = divmod(rem, 60)
        energy_timer = f"(+1 через {mins}м {secs}с)"
    else:
        energy_timer = "(Макс)"

    return (
        f"👤 <b>[{title_name}] {safe_name}</b>\n"
        f"⭐ <b>Уровень {user['lvl']}</b> • <code>{user['exp']}/{need_exp} XP</code>\n"
        f"{make_exp_bar(user['exp'], need_exp)}\n\n"
        f"❤️ <b>Здоровье:</b> <code>{user['hp']}/{user['max_hp']}</code>\n"
        f"{make_hp_bar(user['hp'], user['max_hp'])}\n"
        f"⚡ <b>Энергия:</b> <code>{user['energy']}/{MAX_ENERGY}</code> {energy_timer}\n"
        f"{make_energy_bar(user['energy'])}\n\n"
        f"<blockquote>"
        f"💰 <b>Золото:</b> <code>{user['gold']}</code> | 🏆 PvP: <code>{user.get('pvp_wins', 0)}</code>\n"
        f"🗺️ <b>Локация:</b> {loc['name']}\n"
        f"⚔️ <b>Атака:</b> <code>{get_total_dmg(user)}</code> ({sword['name']}{s_plus})\n"
        f"✨ <b>Чары:</b> {ench['name']}\n"
        f"🛡️ <b>Защита:</b> <code>{get_total_def(user)}</code> ({armor['name']}{a_plus})\n"
        f"🐾 <b>Питомец:</b> {pet['name']}\n"
        f"💀 <b>Боссы:</b> <code>{bosses_count}/{len(LOCATIONS)}</code>"
        f"</blockquote>"
    )

def main_keyboard(user: dict):
    loc = LOCATIONS.get(user["current_loc"], LOCATIONS["forest"])
    boss = loc["boss"]
    builder = InlineKeyboardBuilder()
    builder.button(text="🧭 Вылазка (-1 ⚡)", callback_data="explore")
    builder.button(text=f"💀 Босс: {boss['name']} (-2 ⚡)", callback_data="start_boss")
    builder.button(text="🗺️ Локации", callback_data="locations_menu")
    builder.button(text="🏪 Кузница и Магия", callback_data="shop_main")
    builder.button(text="🐾 Питомцы", callback_data="pets_menu")
    builder.button(text="🏅 Титулы", callback_data="titles_menu")
    builder.button(text="🎁 Награда", callback_data="daily_reward")
    builder.button(text="⚔️ Арена / Топ", callback_data="top_players")
    builder.button(text="👥 Друзья (+100 💰)", callback_data="referral_menu")
    builder.button(text="🔄 Обновить", callback_data="profile")
    builder.adjust(1, 1, 2, 2, 2, 2)
    return builder.as_markup()

def battle_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🗡️ Обычный удар", callback_data="bat:normal")
    builder.button(text="🔥 Мощный (x2.2)", callback_data="bat:heavy")
    builder.button(text="🛡️ Блок и удар", callback_data="bat:defend")
    builder.button(text="🧪 Зелье +50 HP (15 💰)", callback_data="bat:heal")
    builder.button(text="🏃 Сбежать из боя", callback_data="bat:flee")
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def shop_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🗡️ Оружие", callback_data="shop_swords")
    builder.button(text="🛡️ Броня", callback_data="shop_armors")
    builder.button(text="🔨 Заточка (+1)", callback_data="shop_forge")
    builder.button(text="🔮 Стол зачарований", callback_data="shop_enchant")
    builder.button(text="🧪 Зелья и Яблоки", callback_data="shop_potions")
    builder.button(text="🔙 В главное меню", callback_data="profile")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()

def apply_level_up(user: dict) -> str:
    msg = ""
    while user["exp"] >= user["lvl"] * 50:
        user["exp"] -= user["lvl"] * 50
        user["lvl"] += 1
        user["max_hp"] += 20
        user["hp"] = user["max_hp"]
        user["base_dmg"] += 3
        msg += f"\n🎉 <b>НОВЫЙ УРОВЕНЬ ({user['lvl']})!</b> Характеристики выросли, HP восстановлено!\n"
    return msg

@dp.message(Command("start"))
async def cmd_start(message: types.Message, command: CommandObject):
    uid = message.from_user.id
    with sqlite3.connect(DB_NAME) as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE user_id = ?", (uid,)).fetchone()
    user = get_user(uid, message.from_user.first_name)
    ref_msg = ""
    if not exists and command.args and command.args.isdigit():
        ref_id = int(command.args)
        if ref_id != uid:
            with sqlite3.connect(DB_NAME) as conn:
                ref_row = conn.execute("SELECT 1 FROM users WHERE user_id = ?", (ref_id,)).fetchone()
            if ref_row:
                user["gold"] += 100
                user["referred_by"] = ref_id
                save_user(user)
                inviter = get_user(ref_id)
                inviter["gold"] += 100
                inviter["referrals"] = inviter.get("referrals", 0) + 1
                save_user(inviter)
                ref_msg = "🎁 <b>Бонус за приглашение: +100 💰!</b>\n\n"
    text = f"{ref_msg}{format_profile(user)}"
    try:
        await message.answer_photo(photo=IMAGES["main"], caption=text, reply_markup=main_keyboard(user), parse_mode="HTML")
    except TelegramBadRequest:
        await message.answer(text=text, reply_markup=main_keyboard(user), parse_mode="HTML")

@dp.callback_query(F.data == "profile")
async def cb_profile(callback: types.CallbackQuery):
    if is_spamming(callback.from_user.id):
        await callback.answer()
        return
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    await render_screen(callback.message, format_profile(user), main_keyboard(user), IMAGES["main"])
    await callback.answer()

@dp.callback_query(F.data == "pets_menu")
async def cb_pets_menu(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    owned = set([p for p in user.get("owned_pets", "").split(",") if p])
    cur_pet = user.get("pet", "none")
    text = f"🐾 <b>Питомник</b>\nБаланс: <code>{user['gold']} 💰</code>\nСпутник: <b>{PETS[cur_pet]['name']}</b>\n\n"
    builder = InlineKeyboardBuilder()
    for pid, pdata in PETS.items():
        if pid == "none":
            continue
        text += f"• <b>{pdata['name']}</b> ({pdata['price']} 💰)\n  <i>{pdata['desc']}</i>\n\n"
        if pid == cur_pet:
            builder.button(text=f"✅ {pdata['name']} (С тобой)", callback_data="noop")
        elif pid in owned:
            builder.button(text=f"🐕 Призвать: {pdata['name']}", callback_data=f"equip_pet:{pid}")
        else:
            builder.button(text=f"💰 Купить {pdata['name']} ({pdata['price']} 💰)", callback_data=f"buy_pet:{pid}")
    builder.button(text="🔙 В меню", callback_data="profile")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("buy_pet:"))
async def cb_buy_pet(callback: types.CallbackQuery):
    pid = callback.data.split(":")[1]
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    pdata = PETS.get(pid)
    if not pdata or user["gold"] < pdata["price"]:
        await callback.answer("Не хватает золота! 💰", show_alert=True)
        return
    owned = set([p for p in user.get("owned_pets", "").split(",") if p])
    owned.add(pid)
    user["gold"] -= pdata["price"]
    user["owned_pets"] = ",".join(owned)
    user["pet"] = pid
    save_user(user)
    await callback.answer(f"🎉 Приручен: {pdata['name']}!", show_alert=True)
    await cb_pets_menu(callback)

@dp.callback_query(F.data.startswith("equip_pet:"))
async def cb_equip_pet(callback: types.CallbackQuery):
    pid = callback.data.split(":")[1]
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if pid in set(user.get("owned_pets", "").split(",")):
        user["pet"] = pid
        save_user(user)
        await callback.answer(f"Спутник {PETS[pid]['name']} рядом!")
    await cb_pets_menu(callback)

@dp.callback_query(F.data == "titles_menu")
async def cb_titles_menu(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    check_achievements(user)
    save_user(user)
    unlocked = set([t for t in user.get("unlocked_titles", "novice").split(",") if t])
    active = user.get("active_title", "novice")
    text = f"🏅 <b>Титулы</b>\nУбито врагов: <code>{user.get('mob_kills', 0)}</code> | Побед PvP: <code>{user.get('pvp_wins', 0)}</code>\n\n"
    builder = InlineKeyboardBuilder()
    for tid, tdata in TITLES.items():
        if tid in unlocked:
            mark = "✅ " if tid == active else "🔓 "
            text += f"{mark}<b>[{tdata['name']}]</b> — {tdata['desc']}\n"
            if tid != active:
                builder.button(text=f"Надеть [{tdata['name']}]", callback_data=f"set_title:{tid}")
        else:
            text += f"🔒 <b>[{tdata['name']}]</b> — {tdata['desc']} <i>(+{tdata['reward']} 💰)</i>\n"
    builder.button(text="🔙 В меню", callback_data="profile")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("set_title:"))
async def cb_set_title(callback: types.CallbackQuery):
    tid = callback.data.split(":")[1]
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if tid in set(user.get("unlocked_titles", "novice").split(",")):
        user["active_title"] = tid
        save_user(user)
    await cb_titles_menu(callback)

@dp.callback_query(F.data == "noop")
async def cb_noop(callback: types.CallbackQuery):
    await callback.answer()

@dp.callback_query(F.data == "referral_menu")
async def cb_referral_menu(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    bot_info = await bot.get_me()
    ref_link = f"https://t.me{bot_info.username}?start={user['user_id']}"
    text = f"👥 <b>Приглашай друзей!</b>\nБонус обоим: +100 💰\nДрузей: {user.get('referrals', 0)}\n\n<code>{ref_link}</code>"
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 В меню", callback_data="profile")
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

def render_battle_screen(user: dict, battle: dict) -> str:
    safe_name = html.escape(user["name"])
    return (
        f"⚔️ <b>СХВАТКА: {battle['name']}</b>\n\n"
        f"👹 <b>Противник:</b> <code>{battle['hp']}/{battle['max_hp']} ❤️</code> (~{battle['dmg']} ур.)\n"
        f"{make_hp_bar(battle['hp'], battle['max_hp'])}\n\n"
        f"🛡️ <b>{safe_name}:</b> <code>{user['hp']}/{user['max_hp']} ❤️</code> | <code>{user['gold']} 💰</code>\n"
        f"{make_hp_bar(user['hp'], user['max_hp'])}\n\n"
        f"<blockquote>{battle['log']}</blockquote>\n\nВыбери приём:"
    )

@dp.callback_query(F.data == "explore")
async def cb_explore(callback: types.CallbackQuery):
    uid = callback.from_user.id
    if is_spamming(uid):
        await callback.answer()
        return
    user = get_user(uid, callback.from_user.first_name)
    if user["hp"] <= 0 or user["energy"] < 1:
        await callback.answer("Не хватает HP или энергии ⚡!", show_alert=True)
        return
    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    user["energy"] -= 1
    loc_id = user["current_loc"]
    loc = LOCATIONS[loc_id]
    img_url = IMAGES.get(loc_id, IMAGES["main"])
    roll = random.random()

    if roll < 0.15:
        found = random.randint(25, 60) * user["lvl"]
        user["gold"] += found
        save_user(user)
        await render_screen(callback.message, f"📦 <b>СУНДУК!</b> Найдено +{found} 💰\n\n{format_profile(user)}", main_keyboard(user), img_url)
        await callback.answer("Сундук! 📦")
        return
    if roll < 0.25:
        heal = int(user["max_hp"] * 0.4)
        user["hp"] = min(user["max_hp"], user["hp"] + heal)
        user["energy"] = min(MAX_ENERGY, user["energy"] + 1)
        save_user(user)
        await render_screen(callback.message, f"⛲ <b>РОДНИК!</b> +{heal} ❤️ и +1 ⚡\n\n{format_profile(user)}", main_keyboard(user), img_url)
        await callback.answer("Источник! ⛲")
        return

    save_user(user)
    monster = random.choice(loc["monsters"]).copy()
    ACTIVE_BATTLES[uid] = {
        "type": "mob", "loc_id": loc_id, "name": monster["name"],
        "hp": monster["hp"], "max_hp": monster["hp"], "dmg": monster["dmg"],
        "gold": monster["gold"], "exp": monster["exp"],
        "log": f"На тебя напал <b>{monster['name']}</b>!"
    }
    await render_screen(callback.message, render_battle_screen(user, ACTIVE_BATTLES[uid]), battle_keyboard(), img_url)
    await callback.answer()

@dp.callback_query(F.data == "start_boss")
async def cb_start_boss(callback: types.CallbackQuery):
    uid = callback.from_user.id
    user = get_user(uid, callback.from_user.first_name)
    if user["hp"] <= 0 or user["energy"] < 2:
        await callback.answer("Нужно HP и 2 ⚡ энергии!", show_alert=True)
        return
    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    user["energy"] -= 2
    save_user(user)
    loc_id = user["current_loc"]
    boss = LOCATIONS[loc_id]["boss"].copy()
    ACTIVE_BATTLES[uid] = {
        "type": "boss", "loc_id": loc_id, "name": boss["name"],
        "hp": boss["hp"], "max_hp": boss["hp"], "dmg": boss["dmg"],
        "gold": boss["gold"], "exp": boss["exp"],
        "bonus_hp": boss["bonus_hp"], "bonus_dmg": boss["bonus_dmg"],
        "reward_text": boss["reward_text"],
        "log": f"Перед тобой босс <b>{boss['name']}</b>!"
    }
    await render_screen(callback.message, render_battle_screen(user, ACTIVE_BATTLES[uid]), battle_keyboard(), IMAGES.get(loc_id, IMAGES["main"]))
    await callback.answer()

@dp.callback_query(F.data.startswith("bat:"))
async def cb_battle_turn(callback: types.CallbackQuery):
    uid = callback.from_user.id
    if is_spamming(uid, 0.35):
        await callback.answer()
        return
    battle = ACTIVE_BATTLES.get(uid)
    user = get_user(uid, callback.from_user.first_name)
    if not battle:
        await render_screen(callback.message, format_profile(user), main_keyboard(user), IMAGES["main"])
        await callback.answer()
        return

    action = callback.data.split(":")[1]
    if action == "flee":
        ACTIVE_BATTLES.pop(uid, None)
        lost = min(user["gold"], 10)
        user["gold"] -= lost
        save_user(user)
        await render_screen(callback.message, f"🏃 Ты сбежал (-{lost} 💰)!\n\n{format_profile(user)}", main_keyboard(user), IMAGES["main"])
        await callback.answer()
        return

    if action == "heal":
        if user["gold"] < 15 or user["hp"] >= user["max_hp"]:
            await callback.answer("Нельзя выпить зелье!", show_alert=True)
            return
        user["gold"] -= 15
        user["hp"] = min(user["max_hp"], user["hp"] + 50)
        save_user(user)
        battle["log"] = "🧪 Выпито зелье (+50 ❤️)!"
        await render_screen(callback.message, render_battle_screen(user, battle), battle_keyboard())
        await callback.answer()
        return

    p_dmg = get_total_dmg(user)
    p_def = get_total_def(user)
    enchant = user.get("enchant", "none")
    pet = user.get("pet", "none")
    log_lines = []
    defending = False
    dmg = 0

    if action == "normal":
        crit = 2 if random.random() < 0.2 else 1
        dmg = random.randint(max(1, p_dmg - 2), p_dmg + 3) * crit
        battle["hp"] -= dmg
        log_lines.append(f"🗡️ Удар на <code>{dmg}</code> урона{' (<b>КРИТ!</b>)' if crit > 1 else ''}.")
    elif action == "heavy":
        if random.random() < 0.35:
            log_lines.append("💨 Ты <b>промахнулся</b>!")
        else:
            dmg = int(random.randint(p_dmg, p_dmg + 5) * 2.2)
            battle["hp"] -= dmg
            log_lines.append(f"🔥 Мощный удар на <code>{dmg}</code> урона!")
    elif action == "defend":
        defending = True
        dmg = max(1, int(p_dmg * 0.5))
        battle["hp"] -= dmg
        log_lines.append(f"🛡️ Блок и удар на <code>{dmg}</code> урона.")

    if dmg > 0:
        if enchant == "fire":
            battle["hp"] -= 6
            log_lines.append("🔥 Огонь: +6 урона.")
        elif enchant == "vampirism":
            vamp = max(1, int(dmg * 0.2))
            user["hp"] = min(user["max_hp"], user["hp"] + vamp)
            log_lines.append(f"🧛 Вампиризм: +{vamp} ❤️.")

    if pet == "wolf":
        battle["hp"] -= 8
        log_lines.append("🐺 Волк: 8 урона.")
    elif pet == "phoenix":
        battle["hp"] -= 5
        user["hp"] = min(user["max_hp"], user["hp"] + 8)
        log_lines.append("🔥 Феникс: 5 урона и +8 ❤️.")
    elif pet == "golem":
        battle["hp"] -= 14
        log_lines.append("🗿 Голем: 14 урона.")

    if battle["hp"] <= 0:
        ACTIVE_BATTLES.pop(uid, None)
        gold_gain = int(battle["gold"] * 1.35) if enchant == "looting" else battle["gold"]
        user["gold"] += gold_gain
        user["exp"] += battle["exp"]
        user["mob_kills"] = user.get("mob_kills", 0) + 1
        res = f"🏆 <b>Победа над {battle['name']}!</b> (+{gold_gain} 💰, +{battle['exp']} ✨)\n"
        if battle["type"] == "pvp":
            user["pvp_wins"] = user.get("pvp_wins", 0) + 1
        elif battle["type"] == "boss":
            loc_id = battle["loc_id"]
            d_list = [b for b in user["defeated_bosses"].split(",") if b]
            if loc_id not in d_list:
                d_list.append(loc_id)
                user["defeated_bosses"] = ",".join(d_list)
                user["max_hp"] += battle["bonus_hp"]
                user["hp"] = user["max_hp"]
                user["base_dmg"] += battle["bonus_dmg"]
                res += f"🌟 {battle['reward_text']}\n"
        res += apply_level_up(user) + check_achievements(user)
        save_user(user)
        await render_screen(callback.message, f"{res}\n{format_profile(user)}", main_keyboard(user), IMAGES["main"])
        await callback.answer("Победа! 🎉")
        return

    raw_hit = random.randint(max(1, battle["dmg"] - 2), battle["dmg"] + 3)
    if defending:
        raw_hit = max(1, raw_hit // 2)
    actual_hit = max(1, raw_hit - p_def)
    user["hp"] = max(0, user["hp"] - actual_hit)
    log_lines.append(f"👹 Враг ударил на <code>{actual_hit}</code> урона.")

    if user["hp"] <= 0:
        ACTIVE_BATTLES.pop(uid, None)
        lost = min(user["gold"], 20)
        user["gold"] -= lost
        save_user(user)
        await render_screen(callback.message, f"💀 <b>Поражение!</b> Потеряно {lost} 💰.\n\n{format_profile(user)}", main_keyboard(user), IMAGES["main"])
        await callback.answer("Поражение 💀")
        return

    battle["log"] = "\n".join(log_lines)
    save_user(user)
    await render_screen(callback.message, render_battle_screen(user, battle), battle_keyboard())
    await callback.answer()
@dp.callback_query(F.data == "locations_menu")
async def cb_locations_menu(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    defeated = set(user["defeated_bosses"].split(","))
    text = f"🗺️ <b>Карта мира</b> (Уровень: {user['lvl']})\n\n"
    builder = InlineKeyboardBuilder()
    for loc_id, loc_data in LOCATIONS.items():
        if user["lvl"] >= loc_data["min_lvl"]:
            mark = "📍 " if user["current_loc"] == loc_id else ""
            st = "✅" if loc_id in defeated else "💀"
            text += f"{mark}<b>{loc_data['name']}</b> ({st})\n<i>{loc_data['desc']}</i>\n\n"
            builder.button(text=f"{mark}{loc_data['name']}", callback_data=f"set_loc:{loc_id}")
        else:
            builder.button(text=f"🔒 {loc_data['name']} ({loc_data['min_lvl']} ур.)", callback_data=f"locked_loc:{loc_data['min_lvl']}")
    builder.button(text="🔙 В меню", callback_data="profile")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup(), IMAGES.get(user["current_loc"], IMAGES["main"]))
    await callback.answer()

@dp.callback_query(F.data.startswith("locked_loc:"))
async def cb_locked_loc(callback: types.CallbackQuery):
    await callback.answer(f"Нужен {callback.data.split(':')[1]} уровень!", show_alert=True)

@dp.callback_query(F.data.startswith("set_loc:"))
async def cb_set_loc(callback: types.CallbackQuery):
    loc_id = callback.data.split(":")[1]
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["lvl"] >= LOCATIONS[loc_id]["min_lvl"]:
        user["current_loc"] = loc_id
        save_user(user)
    await cb_profile(callback)

@dp.callback_query(F.data == "top_players")
async def cb_top_players(callback: types.CallbackQuery):
    uid = callback.from_user.id
    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute("SELECT user_id, name, lvl, gold, pvp_wins, active_title FROM users ORDER BY lvl DESC, pvp_wins DESC LIMIT 10").fetchall()
    text = "🏆 <b>Зал Славы и PvP-Арена</b>\n\n<blockquote>"
    builder = InlineKeyboardBuilder()
    for idx, (tid, name, lvl, gold, pvp, title) in enumerate(rows):
        t_name = TITLES.get(title or "novice", TITLES["novice"])["name"]
        text += f"{idx+1}. [{t_name}] <b>{html.escape(name or 'Герой')}</b> — ⭐{lvl} | ⚔️{pvp or 0} | 💰{gold}\n"
        if tid != uid:
            builder.button(text=f"⚔️ Дуэль: {name} ({lvl} ур.)", callback_data=f"pvp:{tid}")
    text += "</blockquote>"
    builder.button(text="🔙 В меню", callback_data="profile")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup(), IMAGES["arena"])
    await callback.answer()

@dp.callback_query(F.data.startswith("pvp:"))
async def cb_start_pvp(callback: types.CallbackQuery):
    uid = callback.from_user.id
    target_id = int(callback.data.split(":")[1])
    user = get_user(uid, callback.from_user.first_name)
    if user["hp"] <= 0 or user["energy"] < 1:
        await callback.answer("Нужно HP и 1 ⚡!", show_alert=True)
        return
    target = get_user(target_id)
    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    user["energy"] -= 1
    save_user(user)
    ACTIVE_BATTLES[uid] = {
        "type": "pvp", "loc_id": "arena", "name": html.escape(target["name"]),
        "hp": target["max_hp"], "max_hp": target["max_hp"], "dmg": get_total_dmg(target),
        "gold": 35 + target["lvl"] * 10, "exp": 30 + target["lvl"] * 10,
        "log": f"Дуэль против <b>{html.escape(target['name'])}</b>!"
    }
    await render_screen(callback.message, render_battle_screen(user, ACTIVE_BATTLES[uid]), battle_keyboard(), IMAGES["arena"])
    await callback.answer()

@dp.callback_query(F.data == "daily_reward")
async def cb_daily(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    now = time.time()
    diff = now - user["last_daily_time"]
    if diff < DAILY_COOLDOWN:
        rem = int(DAILY_COOLDOWN - diff)
        await callback.answer(f"⏳ Жди {rem // 3600}ч {(rem % 3600) // 60}м!", show_alert=True)
        return
    streak = min(7, user.get("daily_streak", 0) + 1) if diff < DAILY_COOLDOWN * 2 else 1
    bonus = 40 + (streak * 20)
    user["daily_streak"] = streak
    user["gold"] += bonus
    user["energy"] = MAX_ENERGY
    user["last_energy_time"] = now
    user["last_daily_time"] = now
    save_user(user)
    await render_screen(callback.message, f"🎁 <b>День {streak}/7!</b> +{bonus} 💰 и полная энергия ⚡!\n\n{format_profile(user)}", main_keyboard(user), IMAGES["main"])
    await callback.answer()

@dp.callback_query(F.data == "shop_main")
async def cb_shop_main(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    await render_screen(callback.message, f"🏪 <b>Кузница и Магия</b>\nБаланс: <code>{user['gold']} 💰</code> | Опыт: <code>{user['exp']} ✨</code>", shop_main_keyboard())
    await callback.answer()

@dp.callback_query(F.data == "shop_swords")
async def cb_shop_swords(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    lvl = user["sword_lvl"]
    builder = InlineKeyboardBuilder()
    text = f"🗡️ <b>Оружейная</b> (Баланс: {user['gold']} 💰)\nВ руках: <b>{SWORDS[lvl]['name']}</b>\n\n"
    if lvl + 1 < len(SWORDS):
        nxt = SWORDS[lvl + 1]
        text += f"Следующий: <b>{nxt['name']}</b> (+{nxt['dmg']} ур.) — <code>{nxt['price']} 💰</code>"
        builder.button(text=f"Купить {nxt['name']} ({nxt['price']} 💰)", callback_data="buy_next_sword")
    builder.button(text="🔙 Назад", callback_data="shop_main")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "buy_next_sword")
async def cb_buy_sword(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    nxt = user["sword_lvl"] + 1
    if nxt < len(SWORDS) and user["gold"] >= SWORDS[nxt]["price"]:
        user["gold"] -= SWORDS[nxt]["price"]
        user["sword_lvl"] = nxt
        user["sword_plus"] = 0
        save_user(user)
        await callback.answer("Куплено! ⚔️", show_alert=True)
    else:
        await callback.answer("Не хватает золота!", show_alert=True)
    await cb_shop_swords(callback)

@dp.callback_query(F.data == "shop_armors")
async def cb_shop_armors(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    lvl = user["armor_lvl"]
    builder = InlineKeyboardBuilder()
    text = f"🛡️ <b>Бронник</b> (Баланс: {user['gold']} 💰)\nНадето: <b>{ARMORS[lvl]['name']}</b>\n\n"
    if lvl + 1 < len(ARMORS):
        nxt = ARMORS[lvl + 1]
        text += f"Следующая: <b>{nxt['name']}</b> (+{nxt['def']} защ.) — <code>{nxt['price']} 💰</code>"
        builder.button(text=f"Купить {nxt['name']} ({nxt['price']} 💰)", callback_data="buy_next_armor")
    builder.button(text="🔙 Назад", callback_data="shop_main")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "buy_next_armor")
async def cb_buy_armor(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    nxt = user["armor_lvl"] + 1
    if nxt < len(ARMORS) and user["gold"] >= ARMORS[nxt]["price"]:
        user["gold"] -= ARMORS[nxt]["price"]
        user["armor_lvl"] = nxt
        user["armor_plus"] = 0
        save_user(user)
        await callback.answer("Куплено! 🛡️", show_alert=True)
    else:
        await callback.answer("Не хватает золота!", show_alert=True)
    await cb_shop_armors(callback)

@dp.callback_query(F.data == "shop_forge")
async def cb_shop_forge(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    sp, ap = user.get("sword_plus", 0), user.get("armor_plus", 0)
    sc, ac = 40 + sp * 35, 40 + ap * 35
    text = f"🔨 <b>Наковальня</b> (Баланс: {user['gold']} 💰)\n• Меч +{sp} (Шанс {max(30, 100 - sp * 15)}%)\n• Броня +{ap} (Шанс {max(30, 100 - ap * 15)}%)"
    builder = InlineKeyboardBuilder()
    builder.button(text=f"⚔️ Заточить меч ({sc} 💰)", callback_data="forge:sword")
    builder.button(text=f"🛡️ Заточить броню ({ac} 💰)", callback_data="forge:armor")
    builder.button(text="🔙 Назад", callback_data="shop_main")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data.startswith("forge:"))
async def cb_do_forge(callback: types.CallbackQuery):
    key = "sword_plus" if callback.data.split(":")[1] == "sword" else "armor_plus"
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    cur = user.get(key, 0)
    cost = 40 + cur * 35
    if user["gold"] < cost:
        await callback.answer("Не хватает золота!", show_alert=True)
        return
    user["gold"] -= cost
    if random.randint(1, 100) <= max(30, 100 - cur * 15):
        user[key] = cur + 1
        check_achievements(user)
        await callback.answer(f"✨ УСПЕХ! +{user[key]}!", show_alert=True)
    else:
        await callback.answer("💥 Неудача...", show_alert=True)
    save_user(user)
    await cb_shop_forge(callback)

@dp.callback_query(F.data == "shop_enchant")
async def cb_shop_enchant(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    ench = ENCHANTS.get(user.get("enchant", "none"), ENCHANTS["none"])
    text = f"🔮 <b>Стол Зачарований</b> (Опыт: {user['exp']} ✨)\nЧары: <b>{ench['name']}</b> — <i>{ench['desc']}</i>"
    builder = InlineKeyboardBuilder()
    builder.button(text="✨ Зачаровать (40 ✨)", callback_data="do_enchant")
    builder.button(text="🔙 Назад", callback_data="shop_main")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "do_enchant")
async def cb_do_enchant(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["exp"] < 40:
        await callback.answer("Нужно 40 ✨ опыта!", show_alert=True)
        return
    await callback.answer("🔮 Руны крутятся...")
    for f in ["[ ⚔️ Острота II ]", "[ 🧛 Вампиризм ]", "[ 🔥 Заговор огня ]"]:
        await render_screen(callback.message, f"🔮 <b>Магия сгущается...</b>\n\n{f}")
        await asyncio.sleep(0.4)
    pool = [k for k in ENCHANTS if k != "none" and k != user.get("enchant")]
    user["exp"] -= 40
    user["enchant"] = random.choice(pool)
    save_user(user)
    await cb_shop_enchant(callback)

@dp.callback_query(F.data == "shop_potions")
async def cb_shop_potions(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    text = f"🧪 <b>Лавка Алхимика</b>\nHP: {user['hp']}/{user['max_hp']} ❤️ | ⚡: {user['energy']}/{MAX_ENERGY} | 💰: {user['gold']}"
    builder = InlineKeyboardBuilder()
    builder.button(text="🧪 Зелье +50 HP (15 💰)", callback_data="buy_heal_potion")
    builder.button(text="⚡ Эликсир +5 ⚡ (30 💰)", callback_data="buy_energy_potion")
    builder.button(text="🍎 Золотое яблоко 100% HP +3⚡ (45 💰)", callback_data="buy_golden_apple")
    builder.button(text="🔙 Назад", callback_data="shop_main")
    builder.adjust(1)
    await render_screen(callback.message, text, builder.as_markup())
    await callback.answer()

@dp.callback_query(F.data == "buy_heal_potion")
async def cb_buy_heal(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["hp"] < user["max_hp"] and user["gold"] >= 15:
        user["gold"] -= 15
        user["hp"] = min(user["max_hp"], user["hp"] + 50)
        save_user(user)
        await callback.answer("+50 HP! 🧪", show_alert=True)
    else:
        await callback.answer("Недоступно!", show_alert=True)
    await cb_shop_potions(callback)

@dp.callback_query(F.data == "buy_energy_potion")
async def cb_buy_energy(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["energy"] < MAX_ENERGY and user["gold"] >= 30:
        user["gold"] -= 30
        user["energy"] = min(MAX_ENERGY, user["energy"] + 5)
        if user["energy"] == MAX_ENERGY:
            user["last_energy_time"] = time.time()
        save_user(user)
        await callback.answer("+5 ⚡!", show_alert=True)
    else:
        await callback.answer("Недоступно!", show_alert=True)
    await cb_shop_potions(callback)

@dp.callback_query(F.data == "buy_golden_apple")
async def cb_buy_apple(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if (user["hp"] < user["max_hp"] or user["energy"] < MAX_ENERGY) and user["gold"] >= 45:
        user["gold"] -= 45
        user["hp"] = user["max_hp"]
        user["energy"] = min(MAX_ENERGY, user["energy"] + 3)
        if user["energy"] == MAX_ENERGY:
            user["last_energy_time"] = time.time()
        save_user(user)
        await callback.answer("Полное HP и +3 ⚡ 🍎", show_alert=True)
    else:
        await callback.answer("Недоступно!", show_alert=True)
    await cb_shop_potions(callback)

async def main():
    init_db()
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
