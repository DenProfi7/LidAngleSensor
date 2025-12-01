import asyncio
import os
import re
from typing import Optional, Tuple
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, Message, ReplyKeyboardMarkup

from config import BOT_TOKEN
from db import (
    add_account,
    delete_account,
    get_account,
    get_accounts,
    get_leverage,
    get_margin,
    get_order_type,
    get_or_create_user,
    init_db,
    set_leverage,
    set_margin,
    set_order_type,
    set_proxy_enabled,
    update_account_proxy,
)
from mexc_api import validate_proxy, test_futures_keys


class AddAccountFSM(StatesGroup):
    waiting_name = State()
    waiting_api_key = State()
    waiting_api_secret = State()
    waiting_proxy = State()


class EditProxyFSM(StatesGroup):
    waiting_value = State()


class LeverageFSM(StatesGroup):
    waiting_value = State()


SUPPORTED_PROXY_TEXT = (
    "Отправьте прокси.\n"
    "host:port\n"
    "user:pass@host:port\n"
    "http://user:pass@host:port\n"
    "socks5h://user:pass@host:port\n\n"
    "или нажмите ❌ не использовать."
)


MAIN_KB = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📊 Позиции"), KeyboardButton(text="🧾 Ордера")],
        [KeyboardButton(text="⭐ Подписка"), KeyboardButton(text="🔗 Рефералы"), KeyboardButton(text="⚙️ Настройки")],
        [KeyboardButton(text="📜 Правила"), KeyboardButton(text="❓ Помощь")],
    ],
    resize_keyboard=True,
)


SETTINGS_KB = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ Добавить аккаунт", callback_data="add_acc"),
            InlineKeyboardButton(text="🧾 Аккаунты", callback_data="acc_list"),
        ],
        [InlineKeyboardButton(text="📊 Тип лимитного ордера", callback_data="order_type")],
        [
            InlineKeyboardButton(text="💰 Тип маржи", callback_data="margin"),
            InlineKeyboardButton(text="⚖️ Плечо", callback_data="leverage"),
        ],
        [InlineKeyboardButton(text="🗑 Удалить аккаунт", callback_data="del_acc")],
        [InlineKeyboardButton(text="🌐 Прокси", callback_data="proxy_switch")],
    ]
)


def back_to_settings_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="← Назад", callback_data="back_settings")]])


def order_type_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="GTC", callback_data="order_GTC"),
                InlineKeyboardButton(text="IOC", callback_data="order_IOC"),
                InlineKeyboardButton(text="FOK", callback_data="order_FOK"),
            ],
            [InlineKeyboardButton(text="← Назад", callback_data="back_settings")],
        ]
    )


def margin_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="CROSS", callback_data="margin_CROSS"), InlineKeyboardButton(text="ISOLATED", callback_data="margin_ISOLATED")],
            [InlineKeyboardButton(text="← Назад", callback_data="back_settings")],
        ]
    )


def leverage_cancel_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Отмена", callback_data="back_settings")]])


def proxy_panel_keyboard(acc_id: int, enabled: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🟢 Прокси включён" if enabled else "🔴 Прокси выключен",
                    callback_data=f"proxy_toggle_{acc_id}",
                )
            ],
            [InlineKeyboardButton(text="✏️ Изменить прокси", callback_data=f"proxy_edit_{acc_id}")],
            [InlineKeyboardButton(text="← Назад", callback_data="acc_list")],
        ]
    )


def proxy_input_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Не использовать ❌", callback_data="proxy_skip")],
            [InlineKeyboardButton(text="Отмена", callback_data="back_settings")],
        ]
    )


def acc_delete_keyboard(rows):
    kb = []
    for acc_id, name, *_ in rows:
        kb.append([InlineKeyboardButton(text=name, callback_data=f"del_{acc_id}")])
    kb.append([InlineKeyboardButton(text="← Назад", callback_data="back_settings")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def acc_list_keyboard(rows):
    kb = []
    for acc_id, name, *_ in rows:
        kb.append([InlineKeyboardButton(text=name, callback_data=f"proxy_panel_{acc_id}")])
    kb.append([InlineKeyboardButton(text="← Назад", callback_data="back_settings")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


async def safe_edit(msg: Message, text: str, kb: Optional[InlineKeyboardMarkup] = None):
    try:
        await msg.edit_text(text, reply_markup=kb)
    except TelegramBadRequest:
        await msg.answer(text, reply_markup=kb)


def settings_text(accounts_count: int, order_type: str, margin: str, leverage: int) -> str:
    return (
        "⚙️ Ваши настройки\n\n"
        f"• Аккаунтов: {accounts_count}\n"
        f"• Тип лимитного ордера: {order_type}\n"
        f"• Тип маржи: {margin}\n"
        f"• Плечо: {leverage}x\n"
        "• Задержка после позиции: 0.3 сек (скоро)"
    )


def normalize_proxy_string(raw: str) -> Tuple[bool, Optional[str]]:
    raw = raw.strip()
    if not raw:
        return False, None

    if raw.startswith(("http://", "https://", "socks5://", "socks5h://")):
        return True, raw

    m = re.match(r"(?P<user>[^:@]+)(:(?P<pwd>[^@]+))?@(?P<host>[^:]+):(?P<port>\d+)$", raw)
    if m:
        user = quote(m.group("user"))
        pwd = m.group("pwd")
        if pwd:
            return True, f"http://{user}:{quote(pwd)}@{m.group('host')}:{m.group('port')}"
        return True, f"http://{user}@{m.group('host')}:{m.group('port')}"

    m = re.match(r"(?P<host>[^:]+):(?P<port>\d+)$", raw)
    if m:
        return True, f"http://{m.group('host')}:{m.group('port')}"

    return False, None


bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


@dp.message(CommandStart())
async def start_cmd(message: Message):
    text = (
        "👋 Добро пожаловать!\n\n"
        "Я — торговый бот для платформы MEXC, предназначенный для групповых действий.\n\n"
        "📌 Для списка команд введите /help."
    )
    await message.answer(text, reply_markup=MAIN_KB)


@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("Раздел «Помощь» — в разработке.")


@dp.message(F.text == "📊 Позиции")
@dp.message(F.text == "🧾 Ордера")
@dp.message(F.text == "⭐ Подписка")
@dp.message(F.text == "🔗 Рефералы")
@dp.message(F.text == "📜 Правила")
@dp.message(F.text == "❓ Помощь")
async def placeholders(message: Message):
    mapping = {
        "📊 Позиции": "Раздел «Позиции» — в разработке.",
        "🧾 Ордера": "Раздел «Ордера» — в разработке.",
        "⭐ Подписка": "Раздел «Подписка» — в разработке.",
        "🔗 Рефералы": "Раздел «Рефералы» — в разработке.",
        "📜 Правила": "Раздел «Правила» — в разработке.",
        "❓ Помощь": "Помощь в разработке.",
    }
    await message.answer(mapping[message.text])


async def send_settings(message: Message, user_id: int):
    accounts = await get_accounts(user_id)
    order_type = await get_order_type(user_id)
    margin = await get_margin(user_id)
    lev = await get_leverage(user_id)
    text = settings_text(len(accounts), order_type, margin, lev)
    await message.answer(text, reply_markup=SETTINGS_KB)


@dp.message(F.text == "⚙️ Настройки")
async def settings_menu(message: Message):
    user_id = await get_or_create_user(message.from_user.id)
    await send_settings(message, user_id)


@dp.callback_query(F.data == "back_settings")
async def back_settings(cb: CallbackQuery):
    user_id = await get_or_create_user(cb.from_user.id)
    accounts = await get_accounts(user_id)
    text = settings_text(len(accounts), await get_order_type(user_id), await get_margin(user_id), await get_leverage(user_id))
    await safe_edit(cb.message, text, SETTINGS_KB)
    await cb.answer()


@dp.callback_query(F.data == "add_acc")
async def add_acc_start(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(AddAccountFSM.waiting_name)
    await safe_edit(cb.message, "Введи название аккаунта:", back_to_settings_kb())
    await cb.answer()


@dp.message(AddAccountFSM.waiting_name)
async def acc_name_step(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(AddAccountFSM.waiting_api_key)
    await message.answer("Введи API KEY:")


@dp.message(AddAccountFSM.waiting_api_key)
async def acc_key_step(message: Message, state: FSMContext):
    await state.update_data(api_key=message.text.strip())
    await state.set_state(AddAccountFSM.waiting_api_secret)
    await message.answer("Введи API SECRET:")


@dp.message(AddAccountFSM.waiting_api_secret)
async def acc_secret_step(message: Message, state: FSMContext):
    await state.update_data(api_secret=message.text.strip())
    await state.set_state(AddAccountFSM.waiting_proxy)
    await message.answer(SUPPORTED_PROXY_TEXT, reply_markup=proxy_input_keyboard())


@dp.callback_query(F.data == "proxy_skip")
async def proxy_skip(cb: CallbackQuery, state: FSMContext):
    await finalize_account(cb.message, state, None)
    await cb.answer()


async def finalize_account(origin_message: Message, state: FSMContext, proxy_value: Optional[str]):
    data = await state.get_data()
    name = data.get("name", "")
    api_key = data.get("api_key", "")
    api_secret = data.get("api_secret", "")

    user_id = await get_or_create_user(origin_message.from_user.id)

    await origin_message.answer("Проверяю данные…")
    ok, resp = await test_futures_keys(api_key, api_secret, proxy_value)
    if not ok:
        await origin_message.answer(f"❌ Ошибка: {resp}")
        await state.clear()
        return

    await add_account(user_id, name, api_key, api_secret, proxy_value)
    await origin_message.answer(f"✅ Аккаунт {name} добавлен.")
    await state.clear()


@dp.message(AddAccountFSM.waiting_proxy)
async def acc_proxy_step(message: Message, state: FSMContext):
    proxy_raw = message.text.strip()
    ok, normalized = normalize_proxy_string(proxy_raw)
    if not ok:
        await message.answer("❌ Неверный формат\n\n" + SUPPORTED_PROXY_TEXT)
        return

    valid, err = await validate_proxy(normalized)
    if not valid:
        await message.answer(f"❌ Прокси не работает: {err}")
        return

    await finalize_account(message, state, normalized)


@dp.callback_query(F.data == "acc_list")
async def acc_list(cb: CallbackQuery):
    user_id = await get_or_create_user(cb.from_user.id)
    rows = await get_accounts(user_id)
    if not rows:
        await safe_edit(cb.message, "Аккаунтов нет.", SETTINGS_KB)
        return await cb.answer()

    lines = ["🧾 Аккаунты:", ""]
    for acc_id, name, enabled, proxy in rows:
        badge = "🟢" if enabled else "🔴"
        current = proxy if proxy else "нет"
        lines.append(f"• {name} {badge} ({current})")

    await safe_edit(cb.message, "\n".join(lines), acc_list_keyboard(rows))
    await cb.answer()


@dp.callback_query(F.data.regexp(r"^proxy_panel_"))
async def proxy_panel(cb: CallbackQuery):
    acc_id = int(cb.data.split("_")[2])
    user_id = await get_or_create_user(cb.from_user.id)
    acc = await get_account(user_id, acc_id)
    if not acc:
        await cb.answer("Ошибка")
        return

    acc_id, name, enabled, proxy, *_ = acc
    text = (
        f"🌐 Прокси для <b>{name}</b>\n"
        f"Статус: {'🟢 включён' if enabled else '🔴 выключен'}\n"
        f"Текущий прокси: {proxy if proxy else 'нет'}"
    )
    await safe_edit(cb.message, text, proxy_panel_keyboard(acc_id, enabled))
    await cb.answer()


@dp.callback_query(F.data.regexp(r"^proxy_toggle_"))
async def proxy_toggle(cb: CallbackQuery):
    acc_id = int(cb.data.split("_")[2])
    user_id = await get_or_create_user(cb.from_user.id)
    acc = await get_account(user_id, acc_id)
    if not acc:
        return await cb.answer("Ошибка")
    _, _, enabled, _, *_ = acc
    new_val = 0 if enabled else 1
    await set_proxy_enabled(user_id, acc_id, new_val)
    await proxy_panel(cb)


@dp.callback_query(F.data.regexp(r"^proxy_edit_"))
async def proxy_edit(cb: CallbackQuery, state: FSMContext):
    acc_id = int(cb.data.split("_")[2])
    await state.set_state(EditProxyFSM.waiting_value)
    await state.update_data(acc_id=acc_id)
    await safe_edit(cb.message, SUPPORTED_PROXY_TEXT, proxy_input_keyboard())
    await cb.answer()


@dp.message(EditProxyFSM.waiting_value)
async def save_proxy(message: Message, state: FSMContext):
    data = await state.get_data()
    acc_id = data.get("acc_id")
    user_id = await get_or_create_user(message.from_user.id)

    proxy_raw = message.text.strip()
    ok, normalized = normalize_proxy_string(proxy_raw)
    if not ok:
        return await message.answer("❌ Неверный формат\n\n" + SUPPORTED_PROXY_TEXT)

    valid, err = await validate_proxy(normalized)
    if not valid:
        return await message.answer(f"❌ Прокси не работает: {err}")

    acc = await get_account(user_id, acc_id)
    if not acc:
        await state.clear()
        return await message.answer("Аккаунт не найден.")

    await update_account_proxy(user_id, acc_id, normalized)
    await state.clear()
    await message.answer(f"✅ Прокси обновлён для {acc[1]}")


@dp.callback_query(F.data == "proxy_switch")
async def proxy_switch(cb: CallbackQuery):
    user_id = await get_or_create_user(cb.from_user.id)
    rows = await get_accounts(user_id)
    if not rows:
        await safe_edit(cb.message, "Аккаунтов нет.", SETTINGS_KB)
        return await cb.answer()

    kb = acc_list_keyboard(rows)
    text = "Выберите аккаунт для управления прокси"
    await safe_edit(cb.message, text, kb)
    await cb.answer()


@dp.callback_query(F.data == "del_acc")
async def delete_acc(cb: CallbackQuery):
    user_id = await get_or_create_user(cb.from_user.id)
    rows = await get_accounts(user_id)
    if not rows:
        await safe_edit(cb.message, "Аккаунтов нет.", SETTINGS_KB)
        return await cb.answer()

    await safe_edit(cb.message, "Выберите аккаунт для удаления:", acc_delete_keyboard(rows))
    await cb.answer()


@dp.callback_query(F.data.regexp(r"^del_"))
async def confirm_delete(cb: CallbackQuery):
    acc_id = int(cb.data.split("_")[1])
    user_id = await get_or_create_user(cb.from_user.id)
    await delete_account(user_id, acc_id)
    await back_settings(cb)


@dp.callback_query(F.data == "order_type")
async def order_type_menu(cb: CallbackQuery):
    await safe_edit(cb.message, "⚙️ Выберите тип лимитного ордера", order_type_kb())
    await cb.answer()


@dp.callback_query(F.data.regexp(r"^order_"))
async def set_order(cb: CallbackQuery):
    order = cb.data.split("_")[1]
    user_id = await get_or_create_user(cb.from_user.id)
    await set_order_type(user_id, order)
    await back_settings(cb)


@dp.callback_query(F.data == "margin")
async def margin_menu(cb: CallbackQuery):
    current = await get_margin(await get_or_create_user(cb.from_user.id))
    text = (
        "⚙️ Выберите режим маржи\n\n"
        f"Текущее значение: {current}\n\n"
        "• ISOLATED — риск ограничен маржой позиции.\n"
        "• CROSS — единая маржа, риск выше."
    )
    await safe_edit(cb.message, text, margin_kb())
    await cb.answer()


@dp.callback_query(F.data.regexp(r"^margin_"))
async def set_margin_mode(cb: CallbackQuery):
    mode = cb.data.split("_")[1]
    user_id = await get_or_create_user(cb.from_user.id)
    await set_margin(user_id, mode)
    await back_settings(cb)


@dp.callback_query(F.data == "leverage")
async def leverage_prompt(cb: CallbackQuery, state: FSMContext):
    user_id = await get_or_create_user(cb.from_user.id)
    current = await get_leverage(user_id)
    await state.set_state(LeverageFSM.waiting_value)
    text = (
        "⚙️ Введите размер плеча\n\n"
        f"Текущее значение: {current}x\n\n"
        "Введите число (1–200)."
    )
    await safe_edit(cb.message, text, leverage_cancel_kb())
    await cb.answer()


@dp.message(LeverageFSM.waiting_value)
async def leverage_save(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введите число (1–200).")
    value = int(message.text)
    if value < 1 or value > 200:
        return await message.answer("Введите число (1–200).")

    user_id = await get_or_create_user(message.from_user.id)
    await set_leverage(user_id, value)
    await state.clear()
    await message.answer("Плечо обновлено.")


async def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN не задан в окружении")
    await init_db()
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
