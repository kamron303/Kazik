import asyncio
import random
import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton,
    PreCheckoutQuery, CallbackQuery
)
from aiogram.filters import Command

TOKEN = "8481219439:AAHew1lz7LDXoSMff-Z3wv7CkbAQJcNe3vw"
ADMIN_ID = 7955777831  # твой Telegram ID
CHANNEL = "@MAONIK_gift"
BOT_USERNAME = "ludaman_man_bot"

bot = Bot(TOKEN)
dp = Dispatcher()


# ---------------------- DB ---------------------------
async def db_start():
    async with aiosqlite.connect("casino.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance REAL DEFAULT 0,
                referrer INTEGER,
                referred INTEGER DEFAULT 0
            )
        """)
        await db.commit()


async def get_user(user_id):
    async with aiosqlite.connect("casino.db") as db:
        cur = await db.execute("SELECT balance, referrer, referred FROM users WHERE user_id = ?", (user_id,))
        return await cur.fetchone()


async def register_user(user_id, referrer=None):
    async with aiosqlite.connect("casino.db") as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, referrer) VALUES (?, ?)",
            (user_id, referrer)
        )
        await db.commit()


async def add_balance(user_id, amount):
    async with aiosqlite.connect("casino.db") as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.commit()


async def set_balance(user_id, amount):
    async with aiosqlite.connect("casino.db") as db:
        await db.execute("UPDATE users SET balance = ? WHERE user_id = ?", (amount, user_id))
        await db.commit()


# ---------------------- CHECK SUB ----------------------
async def check_sub(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False


def sub_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Подписаться", url=f"https://t.me/{CHANNEL[1:]}")],
            [InlineKeyboardButton(text="✔ Проверить", callback_data="check_sub")]
        ]
    )


# ---------------------- START -----------------------
@dp.message(Command("start"))
async def start(msg: Message):
    user_id = msg.from_user.id

    ref = None
    if msg.text.startswith("/start ref"):
        try:
            ref = int(msg.text.split("ref")[1])
            if ref == user_id:
                ref = None
        except:
            pass

    await register_user(user_id, ref)

    if not await check_sub(user_id):
        return await msg.answer(
            "Чтобы пользоваться ботом — нужно подписаться 👇",
            reply_markup=sub_keyboard()
        )

    bal = await get_user(user_id)
    await msg.answer(
        f"🎰 Добро пожаловать!\n\n"
        f"Ваш баланс: {bal[0]} ⭐\n\n"
        f"/spin – крутить слот\n"
        f"/balance – баланс\n"
        f"/deposit – пополнение\n"
        f"/withdraw – вывод\n"
        f"/ref – реферальная система"
    )


# ---------------------- CHECK SUB CALLBACK ----------------------
@dp.callback_query(F.data == "check_sub")
async def check_sub_btn(call: CallbackQuery):
    if await check_sub(call.from_user.id):
        await call.message.edit_text("🎉 Спасибо за подписку! Теперь можно пользоваться ботом.")
    else:
        await call.answer("Вы не подписались!", show_alert=True)


# ---------------------- REF SYSTEM ----------------------
@dp.message(Command("ref"))
async def ref(msg: Message):
    user_id = msg.from_user.id
    ref_link = f"https://t.me/{BOT_USERNAME}?start=ref{user_id}"

    async with aiosqlite.connect("casino.db") as db:
        cur = await db.execute("SELECT referred FROM users WHERE user_id = ?", (user_id,))
        row = await cur.fetchone()

    referred_count = row[0] if row else 0await msg.answer(
        f"👥 Ваша реферальная ссылка:\n{ref_link}\n\n"
        f"За каждого реферала — +1 ⭐\n"
        f"Приведено: {referred_count}"
    )


async def add_ref_reward(new_user, referrer):
    async with aiosqlite.connect("casino.db") as db:
        await db.execute("UPDATE users SET referred = referred + 1 WHERE user_id = ?", (referrer,))
        await db.commit()
    await add_balance(referrer, 1)


# ---------------------- DEPOSIT ----------------------
@dp.message(Command("deposit"))
async def deposit(msg: Message):
    if not await check_sub(msg.from_user.id):
        return await msg.answer("Подпишись на канал!", reply_markup=sub_keyboard())

    await msg.answer("Отправьте звёзды боту ⭐")


@dp.message(F.successful_payment)
async def payment_received(msg: Message):
    amount = msg.successful_payment.total_amount / 100
    await add_balance(msg.from_user.id, amount)
    await msg.answer(f"Пополнение успешно! +{amount} ⭐")


# ---------------------- SPIN ----------------------
@dp.message(Command("spin"))
async def spin(msg: Message):
    if not await check_sub(msg.from_user.id):
        return await msg.answer("Подпишись на канал!", reply_markup
