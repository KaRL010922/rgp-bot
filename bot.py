import asyncio
import random
import sqlite3
import time
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder


# Вставьте сюда ваш новый токен
TOKEN = "9283816732:AAFgjsMbmdBPZzbE_LiwkohF9xbBYeCeTcQ"

# Настройка прокси для бесплатного PythonAnywhere (на VPS можно убрать session)
bot = Bot(token=TOKEN)


dp = Dispatcher()

DB_NAME = "game.db"
MAX_ENERGY = 10
ENERGY_REGEN_SECONDS = 300  # 1 энергия каждые 5 минут
DAILY_COOLDOWN = 86400      # 24 часа

# Снаряжение в стиле Minecraft: Мечи
SWORDS = [
    {"name": "👊 Кулаки", "dmg": 0, "price": 0},
    {"name": "🪵 Деревянный меч", "dmg": 4, "price": 30},
    {"name": "🪨 Каменный меч", "dmg": 9, "price": 80},
    {"name": "⛓️ Железный меч", "dmg": 16, "price": 180},
    {"name": "🌟 Золотой меч", "dmg": 24, "price": 320},
    {"name": "💎 Алмазный меч", "dmg": 35, "price": 550},
    {"name": "🔥 Незеритовый меч", "dmg": 50, "price": 900},
]

# Снаряжение в стиле Minecraft: Броня
ARMORS = [
    {"name": "👕 Обычная рубаха", "def": 0, "price": 0},
    {"name": "🧥 Кожаная броня", "def": 2, "price": 35},
    {"name": "🔗 Кольчужная броня", "def": 5, "price": 90},
    {"name": "🛡️ Железная броня", "def": 9, "price": 200},
    {"name": "👑 Золотая броня", "def": 14, "price": 350},
    {"name": "💠 Алмазная броня", "def": 21, "price": 600},
    {"name": "🌋 Незеритовая броня", "def": 30, "price": 1000},
]

# Локации, обычные враги и Финальные боссы
LOCATIONS = {
    "forest": {
        "name": "🌲 Тёмный лес",
        "min_lvl": 1,
        "desc": "Тихая чаща для начинающих искателей приключений.",
        "monsters": [
            {"name": "🟢 Лесной слизень", "hp": 22, "dmg": 4, "gold": 12, "exp": 15},
            {"name": "🐺 Дикий волк", "hp": 35, "dmg": 6, "gold": 18, "exp": 22},
        ],
        "boss": {
            "name": "🌳 Древний Энт",
            "hp": 110,
            "dmg": 13,
            "gold": 150,
            "exp": 100,
            "bonus_hp": 15,
            "bonus_dmg": 2,
            "reward_text": "+15 ❤️ к макс. здоровью и +2 ⚔️ к базовой атаке навсегда!"
        }
    },
    "desert": {
        "name": "🏜️ Знойная пустыня",
        "min_lvl": 2,
        "desc": "Раскалённые барханы, полные ядовитых тварей и древних гробниц.",
        "monsters": [
            {"name": "🦂 Гигантский скорпион", "hp": 50, "dmg": 10, "gold": 30, "exp": 38},
            {"name": "🧟 Проклятая мумия", "hp": 65, "dmg": 13, "gold": 42, "exp": 50},
        ],
        "boss": {
            "name": "👑 Фараон Скорпионов",
            "hp": 200,
            "dmg": 22,
            "gold": 350,
            "exp": 220,
            "bonus_hp": 25,
            "bonus_dmg": 4,
            "reward_text": "+25 ❤️ к макс. здоровью и +4 ⚔️ к базовой атаке навсегда!"
        }
    },
    "dungeon": {
        "name": "⛏️ Заброшенные подземелья",
        "min_lvl": 4,
        "desc": "Глубокие шахты, где скрываются свирепые тролли и тёмные маги.",
        "monsters": [
            {"name": "🧌 Пещерный тролль", "hp": 95, "dmg": 19, "gold": 65, "exp": 80},
            {"name": "🧙‍♂️ Тёмный некромант", "hp": 115, "dmg": 24, "gold": 85, "exp": 105},
        ],
        "boss": {
            "name": "👹 Король Гоблинов",
            "hp": 340,
            "dmg": 34,
            "gold": 750,
            "exp": 450,
            "bonus_hp": 40,
            "bonus_dmg": 7,
            "reward_text": "+40 ❤️ к макс. здоровью и +7 ⚔️ к базовой атаке навсегда!"
        }
    },
    "end": {
        "name": "🌋 Край Иссушения",
        "min_lvl": 7,
        "desc": "Мрачное измерение за гранью мира. Сюда суются только легенды.",
        "monsters": [
            {"name": "👾 Эндермен", "hp": 160, "dmg": 32, "gold": 130, "exp": 160},
            {"name": "🔥 Адский ифрит", "hp": 190, "dmg": 38, "gold": 165, "exp": 200},
        ],
        "boss": {
            "name": "🐉 Древний Дракон Края",
            "hp": 600,
            "dmg": 52,
            "gold": 1500,
            "exp": 1000,
            "bonus_hp": 80,
            "bonus_dmg": 15,
            "reward_text": "+80 ❤️ к макс. здоровью и +15 ⚔️ к базовой атаке навсегда!"
        }
    }
}

def init_db():
    """Создает базу данных и таблицу игроков."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                name TEXT,
                lvl INTEGER,
                exp INTEGER,
                hp INTEGER,
                max_hp INTEGER,
                base_dmg INTEGER,
                gold INTEGER,
                sword_lvl INTEGER,
                armor_lvl INTEGER,
                energy INTEGER,
                last_energy_time REAL,
                last_daily_time REAL,
                current_loc TEXT,
                defeated_bosses TEXT
            )
        """)

def update_user_energy(user: dict) -> dict:
    """Пересчитывает восстановление энергии по прошедшему времени."""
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
    """Загружает игрока из БД или создает нового."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()

        if row:
            user = dict(row)
            return update_user_energy(user)

        now = time.time()
        new_user = {
            "user_id": user_id,
            "name": name,
            "lvl": 1,
            "exp": 0,
            "hp": 100,
            "max_hp": 100,
            "base_dmg": 8,
            "gold": 40,
            "sword_lvl": 0,
            "armor_lvl": 0,
            "energy": MAX_ENERGY,
            "last_energy_time": now,
            "last_daily_time": 0.0,
            "current_loc": "forest",
            "defeated_bosses": "",
        }
        save_user(new_user)
        return new_user

def save_user(user: dict):
    """Сохраняет игрока в БД."""
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT OR REPLACE INTO users (
                user_id, name, lvl, exp, hp, max_hp, base_dmg, gold,
                sword_lvl, armor_lvl, energy, last_energy_time, last_daily_time,
                current_loc, defeated_bosses
            ) VALUES (
                :user_id, :name, :lvl, :exp, :hp, :max_hp, :base_dmg, :gold,
                :sword_lvl, :armor_lvl, :energy, :last_energy_time, :last_daily_time,
                :current_loc, :defeated_bosses
            )
        """, user)

def get_total_dmg(user: dict) -> int:
    return user["base_dmg"] + SWORDS[user["sword_lvl"]]["dmg"]

def get_total_def(user: dict) -> int:
    return ARMORS[user["armor_lvl"]]["def"]

def format_profile(user: dict) -> str:
    """Формирует текст профиля."""
    need_exp = user["lvl"] * 50
    sword = SWORDS[user["sword_lvl"]]
    armor = ARMORS[user["armor_lvl"]]
    loc = LOCATIONS.get(user["current_loc"], LOCATIONS["forest"])
    bosses_count = len([b for b in user["defeated_bosses"].split(",") if b])

    if user["energy"] < MAX_ENERGY:
        rem = int(ENERGY_REGEN_SECONDS - (time.time() - user["last_energy_time"]))
        rem = max(0, rem)
        mins, secs = divmod(rem, 60)
        energy_str = f"{user['energy']}/{MAX_ENERGY} (⏳ +1 через {mins}м {secs}с)"
    else:
        energy_str = f"{user['energy']}/{MAX_ENERGY} (Максимум)"

    return (
        f"👤 **Герой:** {user['name']}\n"
        f"⭐ **Уровень:** {user['lvl']} (Опыт: {user['exp']}/{need_exp})\n"
        f"❤️ **Здоровье:** {user['hp']}/{user['max_hp']}\n"
        f"⚡ **Энергия:** {energy_str}\n"
        f"💰 **Золото:** {user['gold']}\n"
        f"━━━━━━━━━━━━━━\n"
        f"🗺️ **Локация:** {loc['name']}\n"
        f"⚔️ **Атака:** {get_total_dmg(user)} ({sword['name']})\n"
        f"🛡️ **Защита:** {get_total_def(user)} ({armor['name']})\n"
        f"💀 **Побеждено боссов:** {bosses_count}/{len(LOCATIONS)}"
    )

def main_keyboard(user: dict):
    loc = LOCATIONS.get(user["current_loc"], LOCATIONS["forest"])
    boss = loc["boss"]
    builder = InlineKeyboardBuilder()
    builder.button(text="⚔️ В бой! (-1 ⚡)", callback_data="fight_mob")
    builder.button(text=f"💀 Босс: {boss['name']} (-2 ⚡)", callback_data="fight_boss")
    builder.button(text="🗺️ Локации", callback_data="locations_menu")
    builder.button(text="🏪 Магазин", callback_data="shop_main")
    builder.button(text="🎁 Подарок", callback_data="daily_reward")
    builder.button(text="🏆 Топ-10", callback_data="top_players")
    builder.button(text="👤 Профиль", callback_data="profile")
    builder.adjust(1, 1, 2, 2, 1)
    return builder.as_markup()

def shop_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🗡️ Оружие (Мечи)", callback_data="shop_swords")
    builder.button(text="🛡️ Броня (Доспехи)", callback_data="shop_armors")
    builder.button(text="🧪 Аптечка и Зелья", callback_data="shop_potions")
    builder.button(text="🔙 В главное меню", callback_data="profile")
    builder.adjust(2, 1, 1)
    return builder.as_markup()
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user = get_user(message.from_user.id, message.from_user.first_name)
    text = (
        f"Добро пожаловать в **Подземелье Судьбы**, {user['name']}!\n\n"
        "Исследуй локации, собирай незеритовую броню и одолей всех финальных боссов!\n\n"
        + format_profile(user)
    )
    await message.answer(text, reply_markup=main_keyboard(user), parse_mode="Markdown")

@dp.callback_query(F.data == "profile")
async def cb_profile(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    await callback.message.edit_text(
        format_profile(user), reply_markup=main_keyboard(user), parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "locations_menu")
async def cb_locations_menu(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    cur_loc = LOCATIONS[user["current_loc"]]
    defeated = set(user["defeated_bosses"].split(","))

    text = (
        f"🗺️ **Карта мира**\n"
        f"Твой уровень: **{user['lvl']} ⭐**\n"
        f"Текущая локация: **{cur_loc['name']}**\n\n"
    )

    builder = InlineKeyboardBuilder()
    for loc_id, loc_data in LOCATIONS.items():
        is_unlocked = user["lvl"] >= loc_data["min_lvl"]
        boss_status = "✅ Босс повержен" if loc_id in defeated else f"💀 Босс: {loc_data['boss']['name']}"

        if is_unlocked:
            mark = "📍 " if user["current_loc"] == loc_id else ""
            text += f"{mark}**{loc_data['name']}** (с {loc_data['min_lvl']} ур.) — {boss_status}\n_{loc_data['desc']}_\n\n"
            builder.button(text=f"{mark}{loc_data['name']}", callback_data=f"set_loc:{loc_id}")
        else:
            text += f"🔒 **{loc_data['name']}** — откроется на **{loc_data['min_lvl']} уровне**\n\n"
            builder.button(text=f"🔒 {loc_data['name']} ({loc_data['min_lvl']} ур.)", callback_data=f"locked_loc:{loc_data['min_lvl']}")

    builder.button(text="🔙 В главное меню", callback_data="profile")
    builder.adjust(1)

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data.startswith("locked_loc:"))
async def cb_locked_loc(callback: types.CallbackQuery):
    req_lvl = callback.data.split(":")[1]
    await callback.answer(f"Эта локация откроется только на {req_lvl} уровне! Тренируйся в доступных землях.", show_alert=True)

@dp.callback_query(F.data.startswith("set_loc:"))
async def cb_set_loc(callback: types.CallbackQuery):
    loc_id = callback.data.split(":")[1]
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    loc_data = LOCATIONS.get(loc_id)

    if not loc_data or user["lvl"] < loc_data["min_lvl"]:
        await callback.answer("Локация пока недоступна!", show_alert=True)
        return

    user["current_loc"] = loc_id
    save_user(user)
    await callback.answer(f"Ты перешёл в локацию: {loc_data['name']}!")
    await cb_profile(callback)

def simulate_battle(user: dict, enemy: dict) -> tuple[bool, int]:
    """Симуляция боя. Возвращает (победил_ли_игрок, осталось_hp_врага)."""
    e_hp = enemy["hp"]
    p_dmg = get_total_dmg(user)
    p_def = get_total_def(user)

    while e_hp > 0 and user["hp"] > 0:
        crit = 2 if random.random() < 0.2 else 1
        hit = random.randint(max(1, p_dmg - 2), p_dmg + 3) * crit
        e_hp -= hit

        if e_hp <= 0:
            break

        raw_e_hit = random.randint(max(1, enemy["dmg"] - 2), enemy["dmg"] + 2)
        actual_e_hit = max(1, raw_e_hit - p_def)
        user["hp"] = max(0, user["hp"] - actual_e_hit)

    return user["hp"] > 0, max(0, e_hp)

def apply_level_up(user: dict) -> str:
    """Проверяет и начисляет новые уровни."""
    msg = ""
    while user["exp"] >= user["lvl"] * 50:
        user["exp"] -= user["lvl"] * 50
        user["lvl"] += 1
        user["max_hp"] += 20
        user["hp"] = user["max_hp"]
        user["base_dmg"] += 3
        msg += f"\n🎉 **НОВЫЙ УРОВЕНЬ ({user['lvl']})!** Характеристики выросли, здоровье восстановлено!\n"
    return msg

@dp.callback_query(F.data == "fight_mob")
async def cb_fight_mob(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)

    if user["hp"] <= 0:
        await callback.answer("Ты без сил! Загляни в Магазин -> Аптечка 🧪", show_alert=True)
        return

    if user["energy"] < 1:
        await callback.answer("Недостаточно энергии ⚡! Подожди восстановления или выпей Эликсир.", show_alert=True)
        return

    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    user["energy"] -= 1

    loc = LOCATIONS[user["current_loc"]]
    monster = random.choice(loc["monsters"]).copy()
    won, _ = simulate_battle(user, monster)

    if won:
        user["gold"] += monster["gold"]
        user["exp"] += monster["exp"]
        result_text = (
            f"⚔️ [{loc['name']}] Ты победил врага **{monster['name']}**!\n"
            f"🎁 Добыча: +{monster['gold']} 💰 | +{monster['exp']} ✨ опыта\n"
        )
        result_text += apply_level_up(user)
    else:
        lost_gold = min(user["gold"], 15)
        user["gold"] -= lost_gold
        result_text = (
            f"💀 **{monster['name']}** оказался сильнее...\n"
            f"Ты потерял {lost_gold} 💰 и еле унёс ноги. Купи аптечку в магазине!"
        )

    save_user(user)
    full_text = f"{result_text}\n━━━━━━━━━━━━━━\n{format_profile(user)}"
    await callback.message.edit_text(full_text, reply_markup=main_keyboard(user), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "fight_boss")
async def cb_fight_boss(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)

    if user["hp"] <= 0:
        await callback.answer("Ты без сил! Сначала вылечись в магазине 🧪", show_alert=True)
        return

    if user["energy"] < 2:
        await callback.answer("Для вызова Босса нужно 2 ⚡ энергии!", show_alert=True)
        return

    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    user["energy"] -= 2

    loc_id = user["current_loc"]
    loc = LOCATIONS[loc_id]
    boss = loc["boss"].copy()
    won, rem_hp = simulate_battle(user, boss)

    if won:
        user["gold"] += boss["gold"]
        user["exp"] += boss["exp"]
        result_text = (
            f"🏆 **ЛЕГЕНДАРНАЯ ПОБЕДА!**\n"
            f"Ты сокрушил босса локации **{boss['name']}**!\n"
            f"🎁 Награда: +{boss['gold']} 💰 | +{boss['exp']} ✨ опыта\n"
        )

        defeated_list = [b for b in user["defeated_bosses"].split(",") if b]
        if loc_id not in defeated_list:
            defeated_list.append(loc_id)
            user["defeated_bosses"] = ",".join(defeated_list)
            user["max_hp"] += boss["bonus_hp"]
            user["hp"] = user["max_hp"]
            user["base_dmg"] += boss["bonus_dmg"]
            result_text += f"🌟 **ТРОФЕЙ ЗА ПЕРВУЮ ПОБЕДУ:** {boss['reward_text']}\n"

        result_text += apply_level_up(user)
    else:
        lost_gold = min(user["gold"], 30)
        user["gold"] -= lost_gold
        result_text = (
            f"☠️ Босс **{boss['name']}** разгромил тебя (у него осталось {rem_hp} ❤️ HP)!\n"
            f"Ты потерял {lost_gold} 💰. Прокачай броню и меч перед реваншем!"
        )

    save_user(user)
    full_text = f"{result_text}\n━━━━━━━━━━━━━━\n{format_profile(user)}"
    await callback.message.edit_text(full_text, reply_markup=main_keyboard(user), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "top_players")
async def cb_top_players(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)

    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT name, lvl, exp, gold FROM users
            ORDER BY lvl DESC, exp DESC, gold DESC
            LIMIT 10
        """)
        rows = cursor.fetchall()

    medals = ["🥇", "🥈", "🥉"]
    text = "🏆 **Зал Славы — Топ-10 Героев**\n_(сортировка по уровню и золоту)_\n\n"

    for idx, (name, lvl, exp, gold) in enumerate(rows):
        prefix = medals[idx] if idx < 3 else f"**{idx + 1}.**"
        text += f"{prefix} **{name}** — ⭐ {lvl} ур. ({exp} ✨) | 💰 {gold}\n"

    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 В главное меню", callback_data="profile")

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "daily_reward")
async def cb_daily(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    now = time.time()
    diff = now - user["last_daily_time"]

    if diff < DAILY_COOLDOWN:
        rem = int(DAILY_COOLDOWN - diff)
        hours = rem // 3600
        mins = (rem % 3600) // 60
        await callback.answer(
            f"⏳ Подарок ещё готовится! Возвращайся через {hours}ч {mins}м.",
            show_alert=True
        )
        return

    bonus_gold = random.randint(50, 120)
    user["gold"] += bonus_gold
    user["energy"] = MAX_ENERGY
    user["last_energy_time"] = now
    user["last_daily_time"] = now
    save_user(user)

    text = (
        f"🎁 **Ежедневный сундук открыт!**\n"
        f"Ты получил: **+{bonus_gold} 💰** и **полное восстановление энергии ⚡**!\n\n"
        f"{format_profile(user)}"
    )
    await callback.message.edit_text(text, reply_markup=main_keyboard(user), parse_mode="Markdown")
    await callback.answer("Награда получена! 🎉")

@dp.callback_query(F.data == "shop_main")
async def cb_shop_main(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    text = (
        f"🏪 **Кузница и Лавка Алхимика**\n"
        f"Твой баланс: **{user['gold']} 💰**\n\n"
        "Выбери раздел, чтобы улучшить снаряжение или пополнить припасы:"
    )
    await callback.message.edit_text(text, reply_markup=shop_main_keyboard(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "shop_swords")
async def cb_shop_swords(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    cur_lvl = user["sword_lvl"]
    cur_sword = SWORDS[cur_lvl]

    builder = InlineKeyboardBuilder()
    text = (
        f"🗡️ **Оружейная (Мечи)**\n"
        f"Твой баланс: **{user['gold']} 💰**\n"
        f"Сейчас в руках: **{cur_sword['name']}** (+{cur_sword['dmg']} к атаке)\n\n"
    )

    if cur_lvl + 1 < len(SWORDS):
        next_sword = SWORDS[cur_lvl + 1]
        text += (
            f"Следующий ранг:\n"
            f"➡️ **{next_sword['name']}** (+{next_sword['dmg']} к атаке)\n"
            f"Цена: **{next_sword['price']} 💰**"
        )
        builder.button(text=f"Купить {next_sword['name']} ({next_sword['price']} 💰)", callback_data="buy_next_sword")
    else:
        text += "🔥 **У тебя максимальное оружие в игре!**"

    builder.button(text="🔙 Назад в магазин", callback_data="shop_main")
    builder.adjust(1)
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "buy_next_sword")
async def cb_buy_sword(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    next_lvl = user["sword_lvl"] + 1

    if next_lvl >= len(SWORDS):
        await callback.answer("Максимальный меч уже куплен!", show_alert=True)
        return

    item = SWORDS[next_lvl]
    if user["gold"] < item["price"]:
        await callback.answer(f"Не хватает золота! Нужно {item['price']} 💰", show_alert=True)
        return

    user["gold"] -= item["price"]
    user["sword_lvl"] = next_lvl
    save_user(user)
    await callback.answer(f"Куплено: {item['name']}! ⚔️", show_alert=True)
    await cb_shop_swords(callback)

@dp.callback_query(F.data == "shop_armors")
async def cb_shop_armors(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    cur_lvl = user["armor_lvl"]
    cur_armor = ARMORS[cur_lvl]

    builder = InlineKeyboardBuilder()
    text = (
        f"🛡️ **Бронник (Доспехи)**\n"
        f"Твой баланс: **{user['gold']} 💰**\n"
        f"Сейчас надето: **{cur_armor['name']}** (+{cur_armor['def']} к защите)\n\n"
    )

    if cur_lvl + 1 < len(ARMORS):
        next_armor = ARMORS[cur_lvl + 1]
        text += (
            f"Следующий ранг:\n"
            f"➡️ **{next_armor['name']}** (+{next_armor['def']} к защите)\n"
            f"Цена: **{next_armor['price']} 💰**"
        )
        builder.button(text=f"Купить {next_armor['name']} ({next_armor['price']} 💰)", callback_data="buy_next_armor")
    else:
        text += "🌋 **У тебя максимальная броня в игре!**"

    builder.button(text="🔙 Назад в магазин", callback_data="shop_main")
    builder.adjust(1)
    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "buy_next_armor")
async def cb_buy_armor(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    next_lvl = user["armor_lvl"] + 1

    if next_lvl >= len(ARMORS):
        await callback.answer("Максимальная броня уже куплена!", show_alert=True)
        return

    item = ARMORS[next_lvl]
    if user["gold"] < item["price"]:
        await callback.answer(f"Не хватает золота! Нужно {item['price']} 💰", show_alert=True)
        return

    user["gold"] -= item["price"]
    user["armor_lvl"] = next_lvl
    save_user(user)
    await callback.answer(f"Куплено: {item['name']}! 🛡️", show_alert=True)
    await cb_shop_armors(callback)

@dp.callback_query(F.data == "shop_potions")
async def cb_shop_potions(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    text = (
        f"🧪 **Аптечка и Лавка Алхимика**\n"
        f"Здоровье: **{user['hp']}/{user['max_hp']} ❤️** | Энергия: **{user['energy']}/{MAX_ENERGY} ⚡**\n"
        f"Твой баланс: **{user['gold']} 💰**\n\n"
        "• **🧪 Зелье исцеления (15 💰)** — лечит +50 HP\n"
        "• **⚡ Эликсир бодрости (30 💰)** — дает +5 ⚡ энергии\n"
        "• **🍎 Золотое яблоко (45 💰)** — лечит 100% HP и дает +3 ⚡"
    )

    builder = InlineKeyboardBuilder()
    builder.button(text="🧪 Зелье исцеления (15 💰)", callback_data="buy_heal_potion")
    builder.button(text="⚡ Эликсир бодрости (30 💰)", callback_data="buy_energy_potion")
    builder.button(text="🍎 Золотое яблоко (45 💰)", callback_data="buy_golden_apple")
    builder.button(text="🔙 Назад в магазин", callback_data="shop_main")
    builder.adjust(1)

    await callback.message.edit_text(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(F.data == "buy_heal_potion")
async def cb_buy_heal(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["hp"] >= user["max_hp"]:
        await callback.answer("Здоровье и так полное! ❤️", show_alert=True)
        return
    if user["gold"] < 15:
        await callback.answer("Нужно 15 💰!", show_alert=True)
        return

    user["gold"] -= 15
    user["hp"] = min(user["max_hp"], user["hp"] + 50)
    save_user(user)
    await callback.answer("Выпито Зелье исцеления (+50 HP)! 🧪", show_alert=True)
    await cb_shop_potions(callback)

@dp.callback_query(F.data == "buy_energy_potion")
async def cb_buy_energy(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["energy"] >= MAX_ENERGY:
        await callback.answer("Энергия уже на максимуме! ⚡", show_alert=True)
        return
    if user["gold"] < 30:
        await callback.answer("Нужно 30 💰!", show_alert=True)
        return

    user["gold"] -= 30
    user["energy"] = min(MAX_ENERGY, user["energy"] + 5)
    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    save_user(user)
    await callback.answer("Выпит Эликсир бодрости (+5 ⚡)! ⚡", show_alert=True)
    await cb_shop_potions(callback)

@dp.callback_query(F.data == "buy_golden_apple")
async def cb_buy_apple(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id, callback.from_user.first_name)
    if user["hp"] >= user["max_hp"] and user["energy"] >= MAX_ENERGY:
        await callback.answer("Здоровье и энергия уже на максимуме!", show_alert=True)
        return
    if user["gold"] < 45:
        await callback.answer("Нужно 45 💰!", show_alert=True)
        return

    user["gold"] -= 45
    user["hp"] = user["max_hp"]
    user["energy"] = min(MAX_ENERGY, user["energy"] + 3)
    if user["energy"] == MAX_ENERGY:
        user["last_energy_time"] = time.time()
    save_user(user)
    await callback.answer("Съедено Золотое яблоко! Полное HP и +3 ⚡ 🍎", show_alert=True)
    await cb_shop_potions(callback)

async def main():
    init_db()
    print("Бот запущен (Локации, Боссы, Топ-10, Магазин, Энергия, SQLite)...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
