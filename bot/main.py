"""
Hasanboy | Dev — Rasmiy Portfolio, Buyurtma & Ikki Tomonlama Aloqa Boti
Aiogram 3.x + SQLite + Granular Owner/Admin Permissions + Deep-Link Routing
"""
import asyncio
from datetime import datetime, timedelta, timezone
import html
import logging
import os
import random
import re
from pathlib import Path
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    CallbackQuery,
    ChatMemberUpdated,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from dotenv import load_dotenv

import db

# ============================================================
# CONFIG & ENVIRONMENT
# ============================================================
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "7034211289"))
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "KhomidjonovH").lstrip("@")
PORTFOLIO_URL = os.getenv("PORTFOLIO_URL", "https://hasanboy-dev.onrender.com")
CHANNEL_NAME = os.getenv("CHANNEL_NAME", "Hasanboy | Dev")
CHANNEL_URL = os.getenv("CHANNEL_URL", "https://t.me/hasanboy_dev")
_LOCAL_ASSET_PHOTO = BASE_DIR / "assets" / "hasanboy-pro.jpg"
PROFILE_PHOTO_PATH = _LOCAL_ASSET_PHOTO if _LOCAL_ASSET_PHOTO.exists() else (BASE_DIR.parent / "images" / "hasanboy-pro.jpg")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN topilmadi! bot/.env faylida yoki Environment Variables'da BOT_TOKEN ni kiriting.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("hasanboy_portfolio_bot")

router = Router()

# Deep-link payload -> Category mapping
DEEPLINK_CATEGORIES = {
    "order_web": "🌐 Veb-sayt yasash",
    "order_landing": "🌐 Veb-sayt yasash",
    "order_bot": "🤖 Telegram bot yasash",
    "order_fullstack": "📱 Ilova / CRM tizim",
    "order_backend": "📱 Ilova / CRM tizim",
    "collab": "🤝 Hamkorlik taklifi",
    "consult": "💬 Bepul konsultatsiya",
    "contact": "📞 Bog'lanish so'rovi",
}

ORDER_CATEGORIES = [
    ("cat_web", "🌐 Veb-sayt", "🌐 Veb-sayt yasash"),
    ("cat_bot", "🤖 Telegram bot", "🤖 Telegram bot yasash"),
    ("cat_app", "📱 Ilova / CRM", "📱 Ilova / CRM tizim"),
    ("cat_ads", "📢 Reklama", "📢 Kanalda reklama"),
    ("cat_collab", "🤝 Hamkorlik", "🤝 Hamkorlik / Ish taklifi"),
    ("cat_other", "💬 Boshqa taklif", "💬 Boshqa taklif / Savol"),
]

CATEGORY_MAP = {key: full_title for key, _btn, full_title in ORDER_CATEGORIES}

PERM_LABELS = {
    "can_view_orders": "📋 Buyurtmalarni ko'rish",
    "can_mark_done": "✅ Bajarildi / O'qildi belgilash",
    "can_reply": "✉️ Mijozlarga javob yozish",
    "can_broadcast": "📢 Hammaga xabar yuborish",
}


# ============================================================
# FSM STATES
# ============================================================
class OrderStates(StatesGroup):
    choosing_category = State()
    entering_message = State()
    choosing_contact = State()
    entering_contact_value = State()


class QuickContactStates(StatesGroup):
    entering_contact = State()
    entering_note = State()


class DirectChatStates(StatesGroup):
    entering_text = State()


class AdminStates(StatesGroup):
    replying_order = State()
    broadcast_message = State()
    direct_user_target = State()
    direct_user_message = State()
    adding_admin = State()


# ============================================================
# PERMISSION HELPERS
# ============================================================
def is_owner(user_id: int) -> bool:
    return user_id == OWNER_ID


def is_any_admin(user_id: int) -> bool:
    if is_owner(user_id):
        return True
    return db.get_admin(user_id) is not None


def has_perm(user_id: int, perm: str) -> bool:
    if is_owner(user_id):
        return True
    adm = db.get_admin(user_id)
    if not adm:
        return False
    return bool(adm[perm])


def get_notify_recipients() -> list[int]:
    """Owner + all admins who have can_view_orders = 1"""
    ids = {OWNER_ID}
    for adm in db.list_admins():
        if adm["can_view_orders"]:
            ids.add(int(adm["user_id"]))
    return list(ids)


# Telegram built-in full-screen festive confetti effect ID
EFFECT_CONFETTI = "5046509860389126442"
UZ_TZ = timezone(timedelta(hours=5))

NEW_YEAR_WISHES = [
    "🎄 2027-yil sizga yangi muvaffaqiyatlar, baraka va yirik loyihalar olib kelsin!",
    "✨ Yangi yilda barcha ezgu orzularingiz ro'yobga chiqsin, ishlaringizda omad yor bo'lsin!",
    "❄️ Xonadoningizdan fayz-baraka, qalbingizdan quvonch hech qachon arimasin!",
    "🎁 2027-yil daromadli g'oyalar, mustahkam sog'liq va yorqin g'alabalar yili bo'lsin!",
    "🎆 Har bir kuningiz bayramona kayfiyat va yangi yutuqlarga boy bo'lsin!",
]


def get_new_year_countdown() -> tuple[str, str]:
    """Returns (full_line, short_badge) for live Tashkent countdown to New Year 2027."""
    now = datetime.now(UZ_TZ)
    target = datetime(2027, 1, 1, 0, 0, 0, tzinfo=UZ_TZ)
    diff = target - now
    if diff.total_seconds() <= 0:
        return (
            "🎆 Yangi 2027-yilingiz muborak bo'lsin!",
            "🎆 2027 muborak!",
        )
    days = diff.days
    hours, rem = divmod(diff.seconds, 3600)
    minutes = rem // 60
    full = f"⏳ Yangi 2027-yilgacha: <b>{days} kun, {hours} soat, {minutes} daqiqa</b> qoldi!"
    short = f"{days} kun {hours} soat"
    return full, short


# ============================================================
# KEYBOARDS
# ============================================================
def main_menu_kb(user_id: int) -> ReplyKeyboardMarkup:
    # Ega (Hasanboy) va tayinlangan adminlar uchun FAQAT admin tugmalari — mijoz tugmalari ko'rinmaydi!
    if is_any_admin(user_id):
        top_row = [KeyboardButton(text="👑 Admin Panel")]
        if has_perm(user_id, "can_view_orders"):
            top_row.append(KeyboardButton(text="📂 Kategoriyalar"))
        rows = [top_row]
        if has_perm(user_id, "can_view_orders"):
            rows.append([
                KeyboardButton(text="🆕 O'qilmaganlar"),
                KeyboardButton(text="⏳ Qilinmaganlar"),
            ])
        msg_row = []
        if has_perm(user_id, "can_broadcast"):
            msg_row.append(KeyboardButton(text="📢 Hammaga xabar"))
        if has_perm(user_id, "can_reply"):
            msg_row.append(KeyboardButton(text="🎯 Aniq kishiga xabar"))
        if msg_row:
            rows.append(msg_row)
        manage_row = []
        if has_perm(user_id, "can_view_orders") or is_owner(user_id):
            manage_row.append(KeyboardButton(text="👥 Foydalanuvchilar"))
        if is_owner(user_id):
            manage_row.append(KeyboardButton(text="🛡️ Adminlar"))
        if manage_row:
            rows.append(manage_row)
        return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

    # Oddiy foydalanuvchilar (mijozlar) uchun to'liq menyu
    rows = [
        [KeyboardButton(text="🚀 Taklif / Buyurtma yuborish")],
        [KeyboardButton(text="📞 Bog'lanish (Raqam / Email)")],
        [
            KeyboardButton(text="📬 Mening murojaatlarim"),
            KeyboardButton(text="🌐 Portfolio & Kanal"),
        ],
        [KeyboardButton(text="🎄 Yangi Yil 2027 & Aksiya")],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
    )


def contact_method_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Telefon raqam qoldirish", callback_data="cmethod:phone")],
            [InlineKeyboardButton(text="✈️ Telegram @username orqali", callback_data="cmethod:telegram")],
            [InlineKeyboardButton(text="✉️ Email manzil qoldirish", callback_data="cmethod:email")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cmethod:cancel")],
        ]
    )


def phone_share_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Raqamni ulashish", request_contact=True)],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True,
    )


def categories_kb() -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(ORDER_CATEGORIES), 2):
        pair = ORDER_CATEGORIES[i : i + 2]
        rows.append([
            InlineKeyboardButton(text=btn_label, callback_data=f"ordercat:{key}")
            for key, btn_label, _full in pair
        ])
    rows.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="ordercat:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def portfolio_links_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌐 Rasmiy Portfolio Sayt", url=PORTFOLIO_URL)],
            [
                InlineKeyboardButton(text="🐙 GitHub (66+ Repo)", url="https://github.com/Hasanboy-Homidjonov"),
                InlineKeyboardButton(text="📢 Kanal (@hasanboy_dev)", url=CHANNEL_URL),
            ],
            [InlineKeyboardButton(text="📁 FileMaster Bot (Bepul OCR/PDF)", url="https://t.me/zip_pdf_docx_bot")],
            [InlineKeyboardButton(text="🚀 Hozir buyurtma / taklif yuborish", callback_data="start_order_flow")],
        ]
    )


def admin_panel_kb(user_id: int) -> InlineKeyboardMarkup:
    stats = db.get_stats()
    rows = []
    if has_perm(user_id, "can_view_orders"):
        rows.append([
            InlineKeyboardButton(
                text=f"📂 Kategoriyalar bo'yicha ({stats['active']})",
                callback_data="adm:cats",
            )
        ])
        rows.append([
            InlineKeyboardButton(
                text=f"🆕 O'qilmagan ({stats['unread']})",
                callback_data="adm:orders:unread",
            ),
            InlineKeyboardButton(
                text=f"⏳ Jarayonda ({stats['active']})",
                callback_data="adm:orders:active",
            ),
        ])
        rows.append([
            InlineKeyboardButton(
                text=f"✅ Bajarilganlar arxivi ({stats['done']})",
                callback_data="adm:orders:done",
            )
        ])

    msg_row = []
    if has_perm(user_id, "can_broadcast"):
        msg_row.append(InlineKeyboardButton(text="📢 Hammaga xabar", callback_data="adm:broadcast"))
    if has_perm(user_id, "can_reply"):
        msg_row.append(InlineKeyboardButton(text="🎯 Aniq kishiga xabar", callback_data="adm:direct_menu"))
    if msg_row:
        rows.append(msg_row)

    if has_perm(user_id, "can_view_orders") or is_owner(user_id):
        rows.append([
            InlineKeyboardButton(
                text=f"👥 Foydalanuvchilar ({stats['users']})",
                callback_data="adm:users:all:0",
            ),
            InlineKeyboardButton(
                text=f"🚫 Bloklaganlar ({stats['blocked_users']})",
                callback_data="adm:users:blocked:0",
            ),
        ])

    if is_owner(user_id):
        rows.append([
            InlineKeyboardButton(
                text=f"🛡️ Adminlarni boshqarish ({stats['admins']})",
                callback_data="adm:admins",
            )
        ])

    rows.append([InlineKeyboardButton(text="🔄 Yangilash", callback_data="adm:home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _bucket_meta(bucket_code: str) -> tuple[str, str]:
    for code, icon, name in db.CATEGORY_BUCKETS:
        if code == bucket_code:
            return icon, name
    return "💬", "Boshqa / Aloqa"


def order_action_kb(
    order_id: int,
    status: str,
    viewer_id: int,
    back_mode: Optional[str] = None,
    cat_bucket: Optional[str] = None,
) -> InlineKeyboardMarkup:
    rows = []
    act_row = []
    if has_perm(viewer_id, "can_mark_done"):
        if status != "done":
            act_row.append(InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"ord:done:{order_id}"))
        else:
            act_row.append(InlineKeyboardButton(text="♻️ Qayta ochish", callback_data=f"ord:reopen:{order_id}"))
        if status == "unread":
            act_row.append(InlineKeyboardButton(text="👁 O'qildi", callback_data=f"ord:read:{order_id}"))
    if act_row:
        rows.append(act_row)

    if has_perm(viewer_id, "can_reply"):
        rows.append([InlineKeyboardButton(text="✉️ Mijozga javob yozish", callback_data=f"ord:reply:{order_id}")])

    if cat_bucket and has_perm(viewer_id, "can_view_orders"):
        icon, name = _bucket_meta(cat_bucket)
        rows.append([
            InlineKeyboardButton(
                text=f"📂 Shu bo'lim: {icon} {name}",
                callback_data=f"adm:cat:{cat_bucket}:active",
            )
        ])

    if back_mode:
        if back_mode.startswith("cat_"):
            # back_mode format: cat_<bucket>_<active|done>
            _, b_code, b_state = back_mode.split("_", 2)
            rows.append([InlineKeyboardButton(text="⬅️ Bo'limga qaytish", callback_data=f"adm:cat:{b_code}:{b_state}")])
        else:
            rows.append([InlineKeyboardButton(text="⬅️ Ro'yxatga qaytish", callback_data=f"adm:orders:{back_mode}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_detail_kb(target_admin_id: int) -> InlineKeyboardMarkup:
    adm = db.get_admin(target_admin_id)
    if not adm:
        return InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="adm:admins")]]
        )
    rows = []
    for perm_key, label in PERM_LABELS.items():
        icon = "✅" if adm[perm_key] else "❌"
        rows.append([
            InlineKeyboardButton(
                text=f"{icon} {label}",
                callback_data=f"admp:toggle:{target_admin_id}:{perm_key}",
            )
        ])
    rows.append([
        InlineKeyboardButton(text="🚫 Barchasini cheklash", callback_data=f"admp:restrict:{target_admin_id}"),
        InlineKeyboardButton(text="🔓 Barchasini ochish", callback_data=f"admp:grant:{target_admin_id}"),
    ])
    rows.append([
        InlineKeyboardButton(text="🗑️ Adminlikdan olish", callback_data=f"admp:remove:{target_admin_id}")
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Adminlar ro'yxati", callback_data="adm:admins")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ============================================================
# FORMATTERS
# ============================================================
def _clean_cat_title(cat: str) -> str:
    """Remove leading emoji from category to avoid double emojis."""
    parts = cat.split(" ", 1)
    if len(parts) == 2 and not parts[0][0].isalnum():
        return parts[1].strip()
    return cat.strip()


def format_order_card(order, is_incoming: bool = False) -> str:
    bucket = db.classify_category(order["category"])
    cat_icon, cat_name = _bucket_meta(bucket)

    status_badges = {
        "unread": "🟡 Yangi (O'qilmagan)",
        "pending": "🔵 Jarayonda",
        "done": "✅ Bajarilgan",
    }
    badge = status_badges.get(order["status"], order["status"])
    uname = f"@{order['username']}" if order["username"] else "username yo'q"
    contact_icons = {"phone": "📱 Telefon", "telegram": "✈️ Telegram", "email": "✉️ Email"}
    c_label = contact_icons.get(order["contact_type"], "📞 Aloqa")
    cat_detail = _clean_cat_title(order["category"])

    title_prefix = "🔔 " if is_incoming else ""
    reply_block = ""
    if order["admin_reply"]:
        reply_block = (
            f"\n\n<blockquote>💬 <b>Yuborilgan javob:</b>\n"
            f"<i>{html.escape(order['admin_reply'])}</i></blockquote>"
        )

    return (
        f"{title_prefix}{cat_icon} <b>{cat_name.upper()}</b>  •  <code>#{order['id']}</code>\n"
        f"<i>{badge}</i>\n\n"
        f"<blockquote>"
        f"📂 <b>Bo'lim:</b> {html.escape(cat_detail)}\n"
        f"👤 <b>Mijoz:</b> {html.escape(order['user_name'])} ({html.escape(uname)})\n"
        f"{c_label}: <code>{html.escape(order['contact_value'])}</code>\n"
        f"🕒 <b>Vaqt:</b> <code>{order['created_at']}</code>  •  🆔 <code>{order['user_id']}</code>"
        f"</blockquote>\n\n"
        f"<blockquote>📝 <b>Buyurtma / Xabar:</b>\n\n"
        f"{html.escape(order['message'])}</blockquote>"
        f"{reply_block}"
    )


def format_admin_home_text(user_id: int) -> str:
    stats = db.get_stats()
    cat_counts = db.get_category_counts(only_active=True)
    role_label = "👑 Ega (Super Admin)" if is_owner(user_id) else "🛡️ Tayinlangan Admin"
    _, ny_short = get_new_year_countdown()

    cat_lines = []
    for code, icon, name in db.CATEGORY_BUCKETS:
        cnt = cat_counts.get(code, 0)
        if cnt > 0:
            cat_lines.append(f"• {icon} {name}: <b>{cnt}</b>")
    cat_summary = (
        "\n\n<blockquote>📂 <b>Aktiv buyurtmalar (bo'limlar):</b>\n\n" + "\n".join(cat_lines) + "</blockquote>"
        if cat_lines
        else ""
    )

    return (
        f"👑 <b>Admin Panel — Hasanboy | Dev</b> 🎄\n"
        f"<i>{role_label}  •  ❄️ 2027: {ny_short}</i>\n\n"
        f"<blockquote>"
        f"📊 <b>Umumiy holat:</b>\n\n"
        f"• 👥 Unikal foydalanuvchilar: <b>{stats['users']}</b>\n"
        f"   ├ 🟢 Faol: <b>{stats['active_users']}</b>\n"
        f"   └ 🚫 Botni bloklagan: <b>{stats['blocked_users']}</b>\n"
        f"• 🆕 O'qilmagan: <b>{stats['unread']}</b>\n"
        f"• ⏳ Jarayonda: <b>{stats['active']}</b>\n"
        f"• ✅ Bajarilgan (arxiv): <b>{stats['done']}</b>\n"
        f"• 🛡️ Adminlar: <b>{stats['admins']}</b>"
        f"</blockquote>"
        f"{cat_summary}"
    )


# ============================================================
# START & MAIN USER COMMANDS
# ============================================================
@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    db.upsert_user(user.id, user.full_name, user.username)

    # Ega va adminlar uchun /start to'g'ridan-to'g'ri Admin Panelni ochadi (mijoz menyusi chiqmaydi)
    if is_any_admin(user.id):
        await message.answer(
            "👑 <b>Admin boshqaruv menyusi faol!</b>",
            reply_markup=main_menu_kb(user.id),
        )
        await message.answer(
            format_admin_home_text(user.id),
            reply_markup=admin_panel_kb(user.id),
        )
        return

    payload = (command.args or "").strip().lower()
    if payload in DEEPLINK_CATEGORIES:
        chosen_cat = DEEPLINK_CATEGORIES[payload]
        if payload == "contact":
            await state.set_state(QuickContactStates.entering_contact)
            await message.answer(
                f"👋 <b>Salom, {html.escape(user.first_name)}!</b>\n\n"
                f"📞 <b>Bog'lanish so'rovi</b>\n\n"
                f"<blockquote>Siz bilan aloqaga chiqishimiz uchun quyidagilardan birini yuboring:\n"
                f"• 📱 Telefon raqamingiz (pastdagi tugma orqali)\n"
                f"• ✈️ Telegram <code>@username</code>\n"
                f"• ✉️ Email manzilingiz</blockquote>",
                reply_markup=phone_share_kb(),
            )
            return

        await state.update_data(category=chosen_cat)
        await state.set_state(OrderStates.entering_message)
        await message.answer(
            f"👋 <b>Salom, {html.escape(user.first_name)}!</b>\n\n"
            f"<blockquote>📂 <b>Tanlangan yo'nalish:</b>\n"
            f"{html.escape(_clean_cat_title(chosen_cat))}</blockquote>\n\n"
            f"📝 <b>Loyiha yoki taklifingiz haqida yozing</b>\n"
            f"<i>Muddat, asosiy funksiyalar yoki taxminiy byudjetni ham qayd etishingiz mumkin.</i>",
            reply_markup=cancel_kb(),
        )
        return

    ny_line, _ = get_new_year_countdown()
    welcome_caption = (
        f"🎄 <b>Assalomu alaykum, {html.escape(user.first_name)}!</b>\n"
        f"✨ <i>Kirib kelayotgan Yangi 2027-yilingiz muborak bo'lsin!</i>\n\n"
        f"Men <b>Hasanboy Homidjonov</b>ning rasmiy portfolio va aloqa botiman.\n"
        f"<i>Full-Stack Developer • React / Next.js • Python &amp; AI Bots</i>\n\n"
        f"<blockquote>❄️ {ny_line}\n"
        f"🎁 <i>Bayram aksiyasi: Yangi yil buyurtmalariga maxsus chegirma va bepul konsultatsiya!</i></blockquote>\n\n"
        f"<blockquote>🚀 <b>Bot imkoniyatlari:</b>\n"
        f"• Veb-sayt, React platforma va Telegram bot buyurtma berish\n"
        f"• Hamkorlik, reklama yoki ish taklifi yuborish\n"
        f"• Telefon, Telegram yoki Email qoldirib bog'lanish\n"
        f"• Murojaat holatini kuzatish va tezkor javob olish</blockquote>\n\n"
        f"🌐 <b>Portfolio:</b> <a href=\"{PORTFOLIO_URL}\">Havola</a>\n"
        f"📢 <b>Kanal:</b> <a href=\"{CHANNEL_URL}\">@hasanboy_dev</a>\n"
        f"👤 <b>Aloqa:</b> @{OWNER_USERNAME}\n\n"
        f"❄️ <i>Bayramona kayfiyat bilan kerakli bo'limni tanlang:</i>"
    )

    if PROFILE_PHOTO_PATH.exists():
        try:
            await message.answer_photo(
                photo=FSInputFile(PROFILE_PHOTO_PATH),
                caption=welcome_caption,
                reply_markup=main_menu_kb(user.id),
                message_effect_id=EFFECT_CONFETTI,
            )
        except Exception:
            await message.answer_photo(
                photo=FSInputFile(PROFILE_PHOTO_PATH),
                caption=welcome_caption,
                reply_markup=main_menu_kb(user.id),
            )
    else:
        await message.answer(
            welcome_caption,
            reply_markup=main_menu_kb(user.id),
            message_effect_id=EFFECT_CONFETTI,
        )


@router.message(F.text == "❌ Bekor qilish")
async def cancel_any_state(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "↩️ <b>Amal bekor qilindi</b>\n\n<i>Asosiy menyuga qaytdingiz.</i>",
        reply_markup=main_menu_kb(message.from_user.id),
    )


def render_new_year_card(first_name: str, wish: Optional[str] = None) -> tuple[str, InlineKeyboardMarkup]:
    ny_line, _ = get_new_year_countdown()
    chosen_wish = wish or NEW_YEAR_WISHES[0]
    text = (
        f"🎄 <b>Yangi 2027-yilingiz muborak, {html.escape(first_name)}!</b> ✨\n\n"
        f"<blockquote>❄️ {ny_line}\n\n"
        f"<i>{chosen_wish}</i>\n"
        f"— <b>Hasanboy Homidjonov</b></blockquote>\n\n"
        f"<blockquote>🎁 <b>Yangi Yil Bayram Aksiyasi:</b>\n"
        f"• 🌐 <b>Veb-sayt / Portfolio / Landing</b> — bayramona maxsus narxda\n"
        f"• 🤖 <b>Telegram Bot &amp; AI tizimlar</b> — bepul serverga o'rnatib berish\n"
        f"• 💡 <b>Texnik konsultatsiya</b> — 100% bepul loyiha rejasi</blockquote>\n\n"
        f"🥂 <i>Yangi yilni zamonaviy sayt yoki bot bilan boshlang!</i>"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Bayram aksiyasi bilan buyurtma berish", callback_data="start_order_flow")],
            [InlineKeyboardButton(text="📢 @hasanboy_dev kanali", url=CHANNEL_URL)],
        ]
    )
    return text, kb


@router.message(Command("newyear"))
@router.message(F.text == "🎄 Yangi Yil 2027 & Aksiya")
async def show_new_year(message: Message) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    text, kb = render_new_year_card(message.from_user.first_name)
    try:
        await message.answer(text, reply_markup=kb, message_effect_id=EFFECT_CONFETTI)
    except Exception:
        await message.answer(text, reply_markup=kb)


@router.callback_query(F.data.in_({"ny:refresh", "ny:wish"}))
async def cb_new_year_action(cb: CallbackQuery) -> None:
    wish = random.choice(NEW_YEAR_WISHES) if cb.data == "ny:wish" else NEW_YEAR_WISHES[0]
    text, kb = render_new_year_card(cb.from_user.first_name, wish=wish)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    toast = "🎄 Yangi bayram tilagi!" if cb.data == "ny:wish" else "❄️ Taymer yangilandi!"
    await cb.answer(toast)


@router.message(Command("portfolio"))
@router.message(F.text.in_({"🌐 Portfolio & Kanal", "🎄 Portfolio & Kanal"}))
async def show_portfolio(message: Message) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    text = (
        f"🎄 <b>Hasanboy | Dev — Portfolio</b>\n"
        f"<i>Full-Stack Web &amp; Telegram Bot Developer • 2027 ✨</i>\n\n"
        f"<blockquote>🛠 <b>Texnologiyalar:</b>\n"
        f"• <b>Frontend:</b> React 19, Next.js 15, TypeScript\n"
        f"• <b>Backend:</b> Node.js, Python (FastAPI, Aiogram)\n"
        f"• <b>Baza &amp; Infra:</b> PostgreSQL, MySQL, Docker</blockquote>\n\n"
        f"<blockquote>🚀 <b>Tanlangan loyihalar (20+ jonli):</b>\n"
        f"• <b>Blogify</b> — React Blog &amp; Admin Panel\n"
        f"• <b>SutHACCP IoT</b> — Real-vaqt sensor monitoring\n"
        f"• <b>Writing Master AI</b> — IELTS &amp; AI platforma\n"
        f"• <b>SmartHR AI</b> — Rekruting tizimi &amp; Bot\n"
        f"• <b>FileMaster Bot</b> — PDF / DOCX / ZIP / OCR</blockquote>\n\n"
        f"<blockquote>📬 <b>Rasmiy sahifalar va aloqa:</b>\n"
        f"• 🌐 <b>Portfolio:</b> <a href=\"{PORTFOLIO_URL}\">Havola</a>\n"
        f"• 📢 <b>Kanal:</b> <a href=\"{CHANNEL_URL}\">@hasanboy_dev</a> (2,700+ obunachi)\n"
        f"• 👤 <b>Telegram:</b> @{OWNER_USERNAME}\n"
        f"• 📱 <b>Telefon:</b> <code>+998 77 459 77 50</code></blockquote>\n\n"
        f"❄️ <i>Kerakli havolani tanlang:</i>"
    )
    await message.answer(text, reply_markup=portfolio_links_kb())


# ============================================================
# ORDER / PROPOSAL SUBMISSION FLOW
# ============================================================
@router.message(Command("order"))
@router.message(F.text.in_({"📝 Taklif / Buyurtma yuborish", "🎁 Taklif / Buyurtma yuborish", "🚀 Taklif / Buyurtma yuborish"}))
async def start_order_cmd(message: Message, state: FSMContext) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    await state.clear()
    await state.set_state(OrderStates.choosing_category)
    await message.answer(
        "🚀 <b>Buyurtma yoki taklif yuborish</b>\n\n"
        "<blockquote>Nima yasatmoqchisiz yoki qaysi masala bo'yicha murojaat qilyapsiz?\n"
        "Quyidan kerakli yo'nalishni tanlang:</blockquote>",
        reply_markup=categories_kb(),
    )


@router.callback_query(F.data == "start_order_flow")
async def start_order_cb(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(OrderStates.choosing_category)
    await cb.message.answer(
        "🚀 <b>Buyurtma yoki taklif yuborish</b>\n\n"
        "<blockquote>Nima yasatmoqchisiz yoki qaysi masala bo'yicha murojaat qilyapsiz?\n"
        "Quyidan kerakli yo'nalishni tanlang:</blockquote>",
        reply_markup=categories_kb(),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("ordercat:"))
async def pick_order_category(cb: CallbackQuery, state: FSMContext) -> None:
    key = cb.data.split(":", 1)[1]
    if key == "cancel":
        await state.clear()
        await cb.message.edit_text("❌ <b>Buyurtma yuborish bekor qilindi.</b>")
        await cb.answer()
        return

    category = CATEGORY_MAP.get(key, "💡 Boshqa taklif")
    await state.update_data(category=category)
    await state.set_state(OrderStates.entering_message)
    await cb.message.edit_text(
        f"<blockquote>📂 <b>Yo'nalish:</b> {html.escape(_clean_cat_title(category))}</blockquote>\n\n"
        f"📝 <b>Buyurtmangiz haqida qisqacha yozing</b>\n"
        f"<i>Qanday funksiyalar kerak, muddat yoki taxminiy byudjet — barchasini erkin yozishingiz mumkin.</i>"
    )
    await cb.message.answer("👇 Xabaringizni kiriting:", reply_markup=cancel_kb())
    await cb.answer()


@router.message(OrderStates.entering_message)
async def receive_order_message(message: Message, state: FSMContext) -> None:
    text = (message.text or message.caption or "").strip()
    if not text:
        await message.answer("⚠️ Iltimos, taklifingiz haqida matn yozib yuboring.")
        return

    await state.update_data(order_text=text)
    await state.set_state(OrderStates.choosing_contact)
    await message.answer(
        "📞 <b>Aloqa usulini tanlang</b>\n\n"
        "Siz bilan qaysi usulda bog'lanish qulay?\n"
        "<i>Telefon raqam, Telegram yoki Email tanlang:</i>",
        reply_markup=contact_method_kb(),
    )


@router.callback_query(F.data.startswith("cmethod:"))
async def pick_contact_method(cb: CallbackQuery, state: FSMContext) -> None:
    method = cb.data.split(":", 1)[1]
    if method == "cancel":
        await state.clear()
        await cb.message.edit_text("❌ <b>Amal bekor qilindi.</b>")
        await cb.message.answer("<i>Asosiy menyu:</i>", reply_markup=main_menu_kb(cb.from_user.id))
        await cb.answer()
        return

    await state.update_data(contact_type=method)

    if method == "telegram":
        uname = f"@{cb.from_user.username}" if cb.from_user.username else f"ID: {cb.from_user.id}"
        if cb.from_user.username:
            await finalize_order_submission(cb.message, cb.from_user, state, "telegram", uname)
            await cb.answer("Yuborildi!")
            return
        await state.set_state(OrderStates.entering_contact_value)
        await cb.message.edit_text(
            "✈️ <b>Aloqa ma'lumoti</b>\n\n"
            "Hisobingizda Telegram <code>@username</code> o'rnatilmagan ekan.\n"
            "<i>Iltimos, telefon raqamingiz yoki boshqa aloqa manzilingizni yozing:</i>"
        )
        await cb.answer()
        return

    await state.set_state(OrderStates.entering_contact_value)
    if method == "phone":
        await cb.message.edit_text(
            "📱 <b>Telefon raqamingizni yuboring</b>\n\n"
            "Pastdagi <b>«📱 Raqamni ulashish»</b> tugmasini bosing\n"
            "yoki qo'lda yozing: <code>+998 90 123 45 67</code>"
        )
        await cb.message.answer("👇 Tugmani bosing yoki raqam yozing:", reply_markup=phone_share_kb())
    elif method == "email":
        await cb.message.edit_text(
            "✉️ <b>Email manzilingizni yuboring</b>\n\n"
            "Namuna: <code>name@gmail.com</code>"
        )
        await cb.message.answer("👇 Email manzilingizni kiriting:", reply_markup=cancel_kb())
    await cb.answer()


@router.message(OrderStates.entering_contact_value)
async def receive_contact_value(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    ctype = data.get("contact_type", "phone")

    if message.contact:
        cval = message.contact.phone_number
        if not cval.startswith("+"):
            cval = f"+{cval}"
        ctype = "phone"
    else:
        cval = (message.text or "").strip()
        if not cval:
            await message.answer("⚠️ Iltimos, aloqa ma'lumotingizni kiriting.")
            return
        if ctype == "email" and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cval):
            await message.answer("⚠️ <b>Email formati noto'g'ri</b>\n\nNamuna: <code>ali@gmail.com</code>")
            return

    await finalize_order_submission(message, message.from_user, state, ctype, cval)


async def finalize_order_submission(
    target_msg: Message,
    user,
    state: FSMContext,
    contact_type: str,
    contact_value: str,
) -> None:
    data = await state.get_data()
    category = data.get("category", "💡 Taklif")
    order_text = data.get("order_text", "")
    await state.clear()

    db.upsert_user(user.id, user.full_name, user.username)
    db.update_user_contact(user.id, contact_type, contact_value)
    order_id = db.create_order(
        user_id=user.id,
        user_name=user.full_name,
        username=user.username or "",
        category=category,
        message=order_text,
        contact_type=contact_type,
        contact_value=contact_value,
    )

    # Confirm to client with festive confetti animation
    confirm_text = (
        f"🎄 <b>Murojaatingiz qabul qilindi!</b> ✨\n\n"
        f"<blockquote>"
        f"📌 <b>Raqam:</b> #{order_id}\n"
        f"📂 <b>Yo'nalish:</b> {html.escape(_clean_cat_title(category))}\n"
        f"📞 <b>Aloqa:</b> <code>{html.escape(contact_value)}</code>"
        f"</blockquote>\n\n"
        f"Hasanboy tez orada murojaatingizni ko'rib chiqadi va shu bot orqali javob beradi. Yangi yilingiz muborak bo'lsin! 🎁"
    )
    try:
        await target_msg.answer(
            confirm_text,
            reply_markup=main_menu_kb(user.id),
            message_effect_id=EFFECT_CONFETTI,
        )
    except Exception:
        await target_msg.answer(confirm_text, reply_markup=main_menu_kb(user.id))

    # Notify Hasanboy (Owner) + permitted Admins with clean category-labeled card
    order = db.get_order(order_id)
    if order:
        bot = target_msg.bot
        bucket = db.classify_category(order["category"])
        notif_text = format_order_card(order, is_incoming=True)
        for admin_id in get_notify_recipients():
            try:
                await bot.send_message(
                    chat_id=admin_id,
                    text=notif_text,
                    reply_markup=order_action_kb(order_id, order["status"], admin_id, cat_bucket=bucket),
                )
            except Exception as e:
                logger.warning("Admin %s ga bildirishnoma yuborilmadi: %s", admin_id, e)


# ============================================================
# QUICK CONTACT & DIRECT TWO-WAY CHAT
# ============================================================
@router.message(Command("contact"))
@router.message(F.text == "📞 Bog'lanish (Raqam / Email)")
async def quick_contact_start(message: Message, state: FSMContext) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    await state.clear()
    await state.set_state(QuickContactStates.entering_contact)
    await message.answer(
        "📞 <b>Bog'lanish uchun aloqa qoldirish</b>\n\n"
        "<blockquote>Pastdagi tugma orqali raqamingizni ulashing yoki yozib yuboring:\n"
        "• 📱 Telefon raqam\n"
        "• ✈️ Telegram <code>@username</code>\n"
        "• ✉️ Email manzil</blockquote>",
        reply_markup=phone_share_kb(),
    )


@router.message(QuickContactStates.entering_contact)
async def quick_contact_got_contact(message: Message, state: FSMContext) -> None:
    if message.contact:
        cval = message.contact.phone_number
        if not cval.startswith("+"):
            cval = f"+{cval}"
        ctype = "phone"
    else:
        cval = (message.text or "").strip()
        if not cval:
            await message.answer("⚠️ Iltimos, telefon raqam, <code>@username</code> yoki email yuboring.")
            return
        if "@" in cval and "." in cval and not cval.startswith("@"):
            ctype = "email"
        elif cval.startswith("@"):
            ctype = "telegram"
        else:
            ctype = "phone"

    await state.update_data(category="📞 Bog'lanish So'rovi", contact_type=ctype, contact_value=cval)
    await state.set_state(QuickContactStates.entering_note)
    await message.answer(
        "📝 <b>Qisqacha izoh qoldiring</b>\n\n"
        "Nima masala bo'yicha bog'lanmoqchisiz?\n"
        "<i>Bir-ikki jumlada yozib yuboring:</i>",
        reply_markup=cancel_kb(),
    )


@router.message(QuickContactStates.entering_note)
async def quick_contact_finish(message: Message, state: FSMContext) -> None:
    note = (message.text or "").strip()
    if not note:
        await message.answer("⚠️ Iltimos, qisqacha izoh yozing.")
        return
    data = await state.get_data()
    await state.update_data(order_text=note)
    await finalize_order_submission(
        message,
        message.from_user,
        state,
        data.get("contact_type", "phone"),
        data.get("contact_value", ""),
    )


@router.message(F.text == "💬 Hasanboyga yozish")
async def direct_chat_start(message: Message, state: FSMContext) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    await state.clear()
    await state.set_state(DirectChatStates.entering_text)
    await message.answer(
        "💬 <b>Hasanboyga to'g'ridan-to'g'ri xabar</b>\n\n"
        "Xabaringizni yozib yuboring — bot uni darhol Hasanboyga yetkazadi va javobi ham shu yerga keladi.",
        reply_markup=cancel_kb(),
    )


@router.message(DirectChatStates.entering_text)
async def direct_chat_send(message: Message, state: FSMContext) -> None:
    text = (message.text or message.caption or "").strip()
    if not text:
        await message.answer("⚠️ Iltimos, matnli xabar yuboring.")
        return
    user = message.from_user
    uname = f"@{user.username}" if user.username else f"ID: {user.id}"
    await state.update_data(category="💬 To'g'ridan-to'g'ri xabar", order_text=text)
    await finalize_order_submission(message, user, state, "telegram", uname)


# ============================================================
# USER'S OWN ORDERS STATUS (MODERN BLOCKQUOTE CARD UI)
# ============================================================
def render_user_orders_view(user_id: int, filter_mode: str = "all") -> tuple[str, InlineKeyboardMarkup]:
    all_orders = db.get_user_orders(user_id, limit=25)
    total_cnt = len(all_orders)
    done_cnt = sum(1 for o in all_orders if o["status"] == "done")
    active_cnt = total_cnt - done_cnt

    if filter_mode == "done":
        shown = [o for o in all_orders if o["status"] == "done"][:8]
        section_label = "✅ Bajarilgan buyurtmalaringiz"
    elif filter_mode == "active":
        shown = [o for o in all_orders if o["status"] != "done"][:8]
        section_label = "⏳ Jarayondagi murojaatlaringiz"
    else:
        shown = all_orders[:8]
        section_label = "📋 Barcha oxirgi murojaatlaringiz"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=("• " if filter_mode == "all" else "") + f"📋 Barchasi ({total_cnt})",
                    callback_data="myord:all",
                ),
                InlineKeyboardButton(
                    text=("• " if filter_mode == "active" else "") + f"⏳ Jarayonda ({active_cnt})",
                    callback_data="myord:active",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=("• " if filter_mode == "done" else "") + f"✅ Bajarilganlar ({done_cnt})",
                    callback_data="myord:done",
                ),
                InlineKeyboardButton(text="🔄 Yangilash", callback_data=f"myord:{filter_mode}"),
            ],
            [InlineKeyboardButton(text="📝 Yangi taklif / buyurtma yuborish", callback_data="start_order_flow")],
        ]
    )

    if not all_orders:
        text = (
            "📭 <b>Mening murojaatlarim</b>\n\n"
            "<blockquote>Sizda hali yuborilgan buyurtma yoki takliflar yo'q.</blockquote>\n\n"
            "👇 <i>Birinchi murojaatingizni yuborish uchun pastdagi tugmani bosing:</i>"
        )
        return text, kb

    header = (
        f"📬 <b>Mening murojaatlarim</b>\n\n"
        f"📊 Jami: <b>{total_cnt}</b>  •  ⏳ Jarayonda: <b>{active_cnt}</b>  •  ✅ Bajarilgan: <b>{done_cnt}</b>\n"
        f"<i>{section_label}</i>\n"
    )

    if not shown:
        return header + "\n<blockquote><i>Bu bo'limda hozircha murojaat yo'q.</i></blockquote>", kb

    status_ui = {
        "unread": ("🟡", "KO'RIB CHIQILMOQDA"),
        "pending": ("🔵", "JARAYONDA"),
        "done": ("✅", "BAJARILGAN"),
    }

    blocks = [header]
    for o in shown:
        icon, label = status_ui.get(o["status"], ("📌", o["status"].upper()))
        cat_clean = _clean_cat_title(o["category"])
        snippet = o["message"][:110] + ("..." if len(o["message"]) > 110 else "")
        time_line = (
            f"🏁 Yakunlangan: <code>{o['updated_at']}</code>"
            if o["status"] == "done"
            else f"🕒 Yuborilgan: <code>{o['created_at']}</code>"
        )
        reply_part = ""
        if o["admin_reply"]:
            rep_snip = o["admin_reply"][:110] + ("..." if len(o["admin_reply"]) > 110 else "")
            reply_part = f"\n\n💬 <b>Hasanboy javobi:</b>\n<i>{html.escape(rep_snip)}</i>"

        card = (
            f"<blockquote>"
            f"<b>#{o['id']}</b>  •  {icon} <b>{label}</b>\n"
            f"📂 <b>{html.escape(cat_clean)}</b>\n\n"
            f"{html.escape(snippet)}"
            f"{reply_part}\n\n"
            f"{time_line}"
            f"</blockquote>"
        )
        blocks.append(card)

    return "\n".join(blocks), kb


@router.message(Command("my"))
@router.message(F.text == "📬 Mening murojaatlarim")
async def show_my_orders(message: Message) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    text, kb = render_user_orders_view(message.from_user.id, "all")
    await message.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith("myord:"))
async def cb_my_orders_filter(cb: CallbackQuery) -> None:
    mode = cb.data.split(":", 1)[1]
    if mode not in ("all", "active", "done"):
        mode = "all"
    text, kb = render_user_orders_view(cb.from_user.id, mode)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    await cb.answer("🔄 Yangilandi")


# ============================================================
# ADMIN PANEL
# ============================================================
@router.message(Command("admin"))
@router.message(F.text == "👑 Admin Panel")
async def open_admin_panel(message: Message, state: FSMContext) -> None:
    if not is_any_admin(message.from_user.id):
        await message.answer("⛔ Bu bo'lim faqat adminlar uchun.")
        return
    await state.clear()
    await message.answer(
        format_admin_home_text(message.from_user.id),
        reply_markup=admin_panel_kb(message.from_user.id),
    )


@router.message(F.text.in_({"🆕 O'qilmaganlar", "⏳ Qilinmaganlar"}))
async def adm_quick_orders_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_any_admin(uid):
        return
    if not has_perm(uid, "can_view_orders"):
        await message.answer("⛔ Sizda buyurtmalarni ko'rish huquqi cheklangan!", reply_markup=main_menu_kb(uid))
        return
    await state.clear()
    mode = "unread" if message.text == "🆕 O'qilmaganlar" else "active"
    orders = db.get_orders_by_filter(mode, limit=20)
    title = "🆕 O'qilmagan (Yangi) buyurtmalar" if mode == "unread" else "⏳ Qilinmagan (Jarayondagi) buyurtmalar"
    if not orders:
        await message.answer(
            f"<b>{title}</b>\n\n<blockquote>🎉 Hozircha bu bo'limda buyurtma yo'q.</blockquote>",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")]]
            ),
        )
        return
    kb_rows = []
    for o in orders:
        icon = "🆕" if o["status"] == "unread" else "⏳"
        short_name = (o["user_name"] or "Mijoz")[:16]
        short_cat = _clean_cat_title(o["category"])[:18]
        kb_rows.append([
            InlineKeyboardButton(
                text=f"{icon} #{o['id']}  •  {short_name} — {short_cat}",
                callback_data=f"ord:view:{o['id']}:{mode}",
            )
        ])
    kb_rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])
    await message.answer(
        f"<b>{title}</b>  •  <code>{len(orders)} ta</code>\n\n"
        f"<i>Batafsil ko'rish, statusni o'zgartirish yoki javob yozish uchun birini tanlang:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


@router.message(F.text == "📢 Hammaga xabar")
async def adm_quick_broadcast_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_any_admin(uid):
        return
    if not has_perm(uid, "can_broadcast"):
        await message.answer("⛔ Sizda hammaga xabar yuborish huquqi cheklangan!", reply_markup=main_menu_kb(uid))
        return
    await state.set_state(AdminStates.broadcast_message)
    total = db.get_stats()["users"]
    await message.answer(
        f"📢 <b>Hammaga xabar yuborish</b>\n\n"
        f"<blockquote>👥 Qabul qiluvchilar: <b>{total} nafar</b></blockquote>\n\n"
        f"<i>Yubormoqchi bo'lgan xabaringizni kiriting (matn, rasm, video yoki fayl):</i>",
        reply_markup=cancel_kb(),
    )


@router.message(F.text == "🎯 Aniq kishiga xabar")
async def adm_quick_direct_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_any_admin(uid):
        return
    if not has_perm(uid, "can_reply"):
        await message.answer("⛔ Sizda xabar yuborish huquqi cheklangan!", reply_markup=main_menu_kb(uid))
        return
    await state.set_state(AdminStates.direct_user_target)
    users = db.get_all_users()[:10]
    rows = []
    for u in users:
        tag = f"@{u['username']}" if u["username"] else str(u["user_id"])
        rows.append([
            InlineKeyboardButton(
                text=f"👤 {u['full_name'][:18]} ({tag})",
                callback_data=f"adm:pickuser:{u['user_id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])
    await message.answer(
        "🎯 <b>Aniq foydalanuvchiga xabar</b>\n\n"
        "Ro'yxatdan tanlang yoki foydalanuvchining <b>Telegram ID</b> yoxud <code>@username</code> ini yozib yuboring:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


@router.message(F.text == "👥 Foydalanuvchilar")
async def adm_quick_users_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_any_admin(uid):
        return
    if not (has_perm(uid, "can_view_orders") or is_owner(uid)):
        await message.answer("⛔ Ruxsat yo'q!", reply_markup=main_menu_kb(uid))
        return
    await state.clear()
    text, kb = render_admin_users_view("all", 0)
    await message.answer(text, reply_markup=kb)


@router.message(F.text == "🛡️ Adminlar")
async def adm_quick_admins_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_owner(uid):
        return
    await state.clear()
    admins = db.list_admins()
    rows = [[InlineKeyboardButton(text="➕ Yangi admin qo'shish", callback_data="admp:add")]]
    for a in admins:
        uname = f"@{a['username']}" if a["username"] else str(a["user_id"])
        active_perms = sum(int(a[k]) for k in db.VALID_PERMS)
        rows.append([
            InlineKeyboardButton(
                text=f"🛡️ {a['full_name'][:16]} ({uname}) • {active_perms}/4 huquq",
                callback_data=f"admp:edit:{a['user_id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])
    await message.answer(
        f"🛡️ <b>Adminlarni boshqarish</b>\n"
        f"<i>Faqat bot egasi uchun</i>\n\n"
        f"<blockquote>"
        f"👑 <b>Asosiy Ega:</b> Hasanboy (<code>{OWNER_ID}</code>)\n"
        f"🛡️ <b>Qo'shimcha adminlar:</b> {len(admins)} ta"
        f"</blockquote>\n\n"
        f"<i>Huquqlarni sozlash yoki adminlikdan olish uchun adminni tanlang:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


def render_admin_categories_view() -> tuple[str, InlineKeyboardMarkup]:
    cat_counts = db.get_category_counts(only_active=True)
    stats = db.get_stats()

    rows = []
    buckets = db.CATEGORY_BUCKETS
    for i in range(0, len(buckets), 2):
        pair = buckets[i : i + 2]
        rows.append([
            InlineKeyboardButton(
                text=f"{icon} {name} ({cat_counts.get(code, 0)})",
                callback_data=f"adm:cat:{code}:active",
            )
            for code, icon, name in pair
        ])
    rows.append([
        InlineKeyboardButton(text=f"📋 Barcha aktiv ({stats['active']})", callback_data="adm:orders:active"),
        InlineKeyboardButton(text=f"✅ Arxiv ({stats['done']})", callback_data="adm:orders:done"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])

    text = (
        f"📂 <b>Buyurtmalar — Kategoriyalar bo'yicha</b>\n\n"
        f"<blockquote>Har bir yo'nalishdagi aktiv (bajarilmagan) murojaatlar alohida ajratilgan.\n"
        f"Ko'rish uchun kerakli bo'limni tanlang:</blockquote>"
    )
    return text, InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(F.text == "📂 Kategoriyalar")
async def adm_quick_categories_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not is_any_admin(uid):
        return
    if not has_perm(uid, "can_view_orders"):
        await message.answer("⛔ Sizda buyurtmalarni ko'rish huquqi cheklangan!", reply_markup=main_menu_kb(uid))
        return
    await state.clear()
    text, kb = render_admin_categories_view()
    await message.answer(text, reply_markup=kb)


@router.callback_query(F.data == "adm:cats")
async def adm_categories_cb(cb: CallbackQuery) -> None:
    if not has_perm(cb.from_user.id, "can_view_orders"):
        await cb.answer("⛔ Sizda buyurtmalarni ko'rish huquqi cheklangan!", show_alert=True)
        return
    text, kb = render_admin_categories_view()
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    await cb.answer()


@router.callback_query(F.data.startswith("adm:cat:"))
async def adm_list_category_orders(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_view_orders"):
        await cb.answer("⛔ Sizda buyurtmalarni ko'rish huquqi cheklangan!", show_alert=True)
        return

    parts = cb.data.split(":")
    b_code = parts[2]
    b_state = parts[3] if len(parts) > 3 else "active"  # active | done
    include_done = b_state == "done"
    icon, name = _bucket_meta(b_code)

    orders = db.get_orders_by_category(b_code, include_done=include_done, limit=20)
    state_label = "✅ Bajarilgan (Arxiv)" if include_done else "⏳ Aktiv (Bajarilmagan)"

    toggle_row = [
        InlineKeyboardButton(
            text=("• " if not include_done else "") + "⏳ Aktiv",
            callback_data=f"adm:cat:{b_code}:active",
        ),
        InlineKeyboardButton(
            text=("• " if include_done else "") + "✅ Arxiv",
            callback_data=f"adm:cat:{b_code}:done",
        ),
    ]

    kb_rows = [toggle_row]
    for o in orders:
        st_icon = "🟡" if o["status"] == "unread" else ("🔵" if o["status"] == "pending" else "✅")
        short_name = (o["user_name"] or "Mijoz")[:18]
        snippet = o["message"].replace("\n", " ")[:20]
        kb_rows.append([
            InlineKeyboardButton(
                text=f"{st_icon} #{o['id']}  •  {short_name} — {snippet}",
                callback_data=f"ord:view:{o['id']}:cat_{b_code}_{b_state}",
            )
        ])
    kb_rows.append([
        InlineKeyboardButton(text="⬅️ Kategoriyalar", callback_data="adm:cats"),
        InlineKeyboardButton(text="👑 Panel", callback_data="adm:home"),
    ])

    if not orders:
        text = (
            f"{icon} <b>{name}</b>  •  <i>{state_label}</i>\n\n"
            f"<blockquote>🎉 Bu bo'limda hozircha buyurtma yo'q.</blockquote>"
        )
    else:
        text = (
            f"{icon} <b>{name}</b>  •  <code>{len(orders)} ta</code>\n"
            f"<i>{state_label} — batafsil ko'rish uchun tanlang:</i>"
        )

    try:
        await cb.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))
    except Exception:
        pass
    await cb.answer()


@router.callback_query(F.data == "adm:home")
async def adm_home_cb(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_any_admin(cb.from_user.id):
        await cb.answer("⛔ Ruxsat yo'q", show_alert=True)
        return
    await state.clear()
    try:
        await cb.message.edit_text(
            format_admin_home_text(cb.from_user.id),
            reply_markup=admin_panel_kb(cb.from_user.id),
        )
    except Exception:
        pass
    await cb.answer()


# ---------------- ORDERS LISTING & STATUS ----------------
@router.callback_query(F.data.startswith("adm:orders:"))
async def adm_list_orders(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_view_orders"):
        await cb.answer("⛔ Sizda buyurtmalarni ko'rish huquqi cheklangan!", show_alert=True)
        return

    mode = cb.data.split(":")[2]  # unread | active | done
    orders = db.get_orders_by_filter(mode, limit=20)
    titles = {
        "unread": "🆕 O'qilmagan (Yangi) buyurtmalar",
        "active": "⏳ Qilinmagan (Jarayondagi) buyurtmalar",
        "done": "✅ Bajarilgan buyurtmalar (Arxiv)",
    }

    if not orders:
        empty_kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")]]
        )
        await cb.message.edit_text(
            f"<b>{titles.get(mode, 'Buyurtmalar')}</b>\n\n"
            f"<blockquote>🎉 Hozircha bu bo'limda buyurtma yo'q.</blockquote>",
            reply_markup=empty_kb,
        )
        await cb.answer()
        return

    kb_rows = []
    for o in orders:
        icon = "🆕" if o["status"] == "unread" else ("⏳" if o["status"] == "pending" else "✅")
        short_name = (o["user_name"] or "Mijoz")[:16]
        short_cat = _clean_cat_title(o["category"])[:18]
        kb_rows.append([
            InlineKeyboardButton(
                text=f"{icon} #{o['id']}  •  {short_name} — {short_cat}",
                callback_data=f"ord:view:{o['id']}:{mode}",
            )
        ])
    kb_rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])

    await cb.message.edit_text(
        f"<b>{titles.get(mode, 'Buyurtmalar')}</b>  •  <code>{len(orders)} ta</code>\n\n"
        f"<i>Batafsil ko'rish, statusni o'zgartirish yoki javob yozish uchun birini tanlang:</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("ord:view:"))
async def adm_view_order(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_view_orders"):
        await cb.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    parts = cb.data.split(":")
    order_id = int(parts[2])
    back_mode = parts[3] if len(parts) > 3 else "active"
    order = db.get_order(order_id)
    if not order:
        await cb.answer("❌ Buyurtma topilmadi", show_alert=True)
        return
    await cb.message.edit_text(
        format_order_card(order),
        reply_markup=order_action_kb(order_id, order["status"], uid, back_mode=back_mode),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("ord:done:"))
async def adm_mark_done(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_mark_done"):
        await cb.answer("⛔ Sizda buyurtma holatini o'zgartirish huquqi cheklangan!", show_alert=True)
        return
    order_id = int(cb.data.split(":")[2])
    db.set_order_status(order_id, "done", uid)
    order = db.get_order(order_id)
    if order:
        await cb.message.edit_text(
            format_order_card(order),
            reply_markup=order_action_kb(order_id, "done", uid, back_mode="active"),
        )
        # Notify client that order is marked completed with sleek card & direct view button
        try:
            cat_clean = _clean_cat_title(order["category"])
            snippet = order["message"][:120] + ("..." if len(order["message"]) > 120 else "")
            done_kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="✅ Bajarilgan buyurtmalarimni ko'rish", callback_data="myord:done")],
                    [InlineKeyboardButton(text="📝 Yangi buyurtma yuborish", callback_data="start_order_flow")],
                ]
            )
            await cb.bot.send_message(
                chat_id=order["user_id"],
                text=(
                    f"🎉 <b>Buyurtmangiz bajarildi!</b> 🎄\n\n"
                    f"<blockquote>"
                    f"<b>#{order_id}</b>  •  ✅ <b>BAJARILGAN</b>\n"
                    f"📂 <b>{html.escape(cat_clean)}</b>\n\n"
                    f"{html.escape(snippet)}\n\n"
                    f"🏁 Yakunlangan: <code>{order['updated_at']}</code>"
                    f"</blockquote>\n\n"
                    f"Hamkorlik uchun katta rahmat! Kirib kelayotgan 2027-yil omadli kelsin ✨"
                ),
                reply_markup=done_kb,
                message_effect_id=EFFECT_CONFETTI,
            )
        except Exception:
            pass
    await cb.answer("✅ Bajarildi! Endi qilinmaganlar ro'yxatidan chiqdi.", show_alert=True)


@router.callback_query(F.data.startswith("ord:read:"))
async def adm_mark_read(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_mark_done"):
        await cb.answer("⛔ Sizda ruxsat cheklangan!", show_alert=True)
        return
    order_id = int(cb.data.split(":")[2])
    db.set_order_status(order_id, "pending", uid)
    order = db.get_order(order_id)
    if order:
        await cb.message.edit_text(
            format_order_card(order),
            reply_markup=order_action_kb(order_id, "pending", uid, back_mode="unread"),
        )
    await cb.answer("👁 O'qildi! O'qilmaganlar ro'yxatidan chiqdi.")


@router.callback_query(F.data.startswith("ord:reopen:"))
async def adm_reopen_order(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_mark_done"):
        await cb.answer("⛔ Ruxsat cheklangan!", show_alert=True)
        return
    order_id = int(cb.data.split(":")[2])
    db.set_order_status(order_id, "pending", uid)
    order = db.get_order(order_id)
    if order:
        await cb.message.edit_text(
            format_order_card(order),
            reply_markup=order_action_kb(order_id, "pending", uid, back_mode="done"),
        )
    await cb.answer("♻️ Qayta jarayonga o'tkazildi!")


# ---------------- REPLY TO ORDER ----------------
@router.callback_query(F.data.startswith("ord:reply:"))
async def adm_start_reply(cb: CallbackQuery, state: FSMContext) -> None:
    uid = cb.from_user.id
    if not has_perm(uid, "can_reply"):
        await cb.answer("⛔ Sizda mijozlarga javob yozish huquqi cheklangan!", show_alert=True)
        return
    order_id = int(cb.data.split(":")[2])
    order = db.get_order(order_id)
    if not order:
        await cb.answer("❌ Murojaat topilmadi", show_alert=True)
        return
    await state.set_state(AdminStates.replying_order)
    await state.update_data(reply_order_id=order_id, reply_user_id=order["user_id"])
    await cb.message.answer(
        f"✉️ <b>Javob yozish</b>  •  <code>#{order_id}</code>\n\n"
        f"👤 Qabul qiluvchi: <b>{html.escape(order['user_name'])}</b>\n"
        f"<i>Matn, rasm yoki fayl yuborishingiz mumkin:</i>",
        reply_markup=cancel_kb(),
    )
    await cb.answer()


@router.message(AdminStates.replying_order)
async def adm_send_reply(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not has_perm(uid, "can_reply"):
        await state.clear()
        await message.answer("⛔ Ruxsat cheklangan.", reply_markup=main_menu_kb(uid))
        return

    data = await state.get_data()
    order_id = data["reply_order_id"]
    target_uid = data["reply_user_id"]
    reply_text = (message.text or message.caption or "[Media fayl]").strip()

    try:
        if message.text:
            await message.bot.send_message(
                chat_id=target_uid,
                text=(
                    f"📩 <b>Hasanboydan javob</b>  •  <code>#{order_id}</code>\n\n"
                    f"<blockquote>{html.escape(message.text)}</blockquote>\n\n"
                    f"<i>Yana savolingiz bo'lsa, bemalol shu yerga yozishingiz mumkin.</i>"
                ),
            )
        else:
            await message.bot.send_message(
                chat_id=target_uid,
                text=f"📩 <b>Hasanboydan javob</b>  •  <code>#{order_id}</code>",
            )
            await message.copy_to(chat_id=target_uid)
        db.save_order_reply(order_id, reply_text, uid)
        await message.answer(
            f"✅ <b>Javob yuborildi!</b>\n\n"
            f"📌 Murojaat: <code>#{order_id}</code>  •  👤 ID: <code>{target_uid}</code>",
            reply_markup=main_menu_kb(uid),
        )
    except TelegramForbiddenError:
        db.set_user_blocked(target_uid, True)
        await message.answer(
            f"🚫 <b>Mijoz botni bloklagan!</b>\n\n"
            f"👤 ID: <code>{target_uid}</code> bloklaganlar ro'yxatiga qo'shildi.",
            reply_markup=main_menu_kb(uid),
        )
    except Exception as e:
        await message.answer(
            f"❌ <b>Mijozga yuborib bo'lmadi</b>\n\n"
            f"<i>Sabab:</i> <code>{html.escape(str(e))}</code>",
            reply_markup=main_menu_kb(uid),
        )
    await state.clear()


# ---------------- BROADCAST TO ALL USERS ----------------
@router.callback_query(F.data == "adm:broadcast")
async def adm_broadcast_start(cb: CallbackQuery, state: FSMContext) -> None:
    if not has_perm(cb.from_user.id, "can_broadcast"):
        await cb.answer("⛔ Sizda hammaga xabar yuborish huquqi cheklangan!", show_alert=True)
        return
    await state.set_state(AdminStates.broadcast_message)
    total = db.get_stats()["users"]
    await cb.message.answer(
        f"📢 <b>Hammaga xabar yuborish</b>\n\n"
        f"<blockquote>👥 Qabul qiluvchilar: <b>{total} nafar</b></blockquote>\n\n"
        f"<i>Yubormoqchi bo'lgan xabaringizni kiriting (matn, rasm, video yoki fayl):</i>",
        reply_markup=cancel_kb(),
    )
    await cb.answer()


@router.message(AdminStates.broadcast_message)
async def adm_broadcast_exec(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not has_perm(uid, "can_broadcast"):
        await state.clear()
        await message.answer("⛔ Ruxsat cheklangan.", reply_markup=main_menu_kb(uid))
        return

    await state.clear()
    users = db.get_all_users()
    sent, failed = 0, 0
    progress_msg = await message.answer(f"⏳ <b>Xabar yuborilmoqda...</b> (0 / {len(users)})")

    for idx, u in enumerate(users, 1):
        try:
            await message.copy_to(chat_id=u["user_id"])
            sent += 1
            if u["is_blocked"]:
                db.set_user_blocked(u["user_id"], False)
        except TelegramForbiddenError:
            db.set_user_blocked(u["user_id"], True)
            failed += 1
        except Exception:
            failed += 1
        if idx % 20 == 0:
            await asyncio.sleep(0.6)

    await progress_msg.edit_text(
        f"📢 <b>Xabar yuborish yakunlandi</b>\n\n"
        f"<blockquote>"
        f"✅ Yuborildi: <b>{sent}</b>\n"
        f"❌ Yuborilmadi (bloklagan): <b>{failed}</b>"
        f"</blockquote>"
    )
    await message.answer("<i>Asosiy menyu:</i>", reply_markup=main_menu_kb(uid))


# ---------------- DIRECT MESSAGE TO SPECIFIC USER ----------------
@router.callback_query(F.data == "adm:direct_menu")
async def adm_direct_menu(cb: CallbackQuery, state: FSMContext) -> None:
    if not has_perm(cb.from_user.id, "can_reply"):
        await cb.answer("⛔ Sizda xabar yuborish huquqi cheklangan!", show_alert=True)
        return
    await state.set_state(AdminStates.direct_user_target)
    users = db.get_all_users()[:10]
    rows = []
    for u in users:
        tag = f"@{u['username']}" if u["username"] else str(u["user_id"])
        rows.append([
            InlineKeyboardButton(
                text=f"👤 {u['full_name'][:18]} ({tag})",
                callback_data=f"adm:pickuser:{u['user_id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])
    await cb.message.edit_text(
        "🎯 <b>Aniq foydalanuvchiga xabar</b>\n\n"
        "Ro'yxatdan tanlang yoki foydalanuvchining <b>Telegram ID</b> yoxud <code>@username</code> ini yozib yuboring:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("adm:pickuser:"))
async def adm_pick_direct_user(cb: CallbackQuery, state: FSMContext) -> None:
    if not has_perm(cb.from_user.id, "can_reply"):
        await cb.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    target_id = int(cb.data.split(":")[2])
    u = db.get_user(target_id)
    name = u["full_name"] if u else str(target_id)
    await state.set_state(AdminStates.direct_user_message)
    await state.update_data(direct_target_id=target_id, direct_target_name=name)
    await cb.message.answer(
        f"✉️ <b>Shaxsiy xabar yuborish</b>\n\n"
        f"👤 Qabul qiluvchi: <b>{html.escape(name)}</b> (<code>{target_id}</code>)\n"
        f"<i>Matn, rasm yoki fayl yuboring:</i>",
        reply_markup=cancel_kb(),
    )
    await cb.answer()


@router.message(AdminStates.direct_user_target)
async def adm_direct_target_typed(message: Message, state: FSMContext) -> None:
    q = (message.text or "").strip()
    if not q:
        await message.answer("⚠️ Telegram ID yoki <code>@username</code> kiriting.")
        return
    found = db.find_user(q)
    if found:
        target_id = int(found["user_id"])
        name = found["full_name"]
    elif q.isdigit():
        target_id = int(q)
        name = f"ID {target_id}"
    else:
        await message.answer("❌ Foydalanuvchi topilmadi.\n<i>Aniq Telegram ID yoki botga kirgan @username kiriting:</i>")
        return

    await state.set_state(AdminStates.direct_user_message)
    await state.update_data(direct_target_id=target_id, direct_target_name=name)
    await message.answer(
        f"✉️ <b>Shaxsiy xabar yuborish</b>\n\n"
        f"👤 Qabul qiluvchi: <b>{html.escape(name)}</b> (<code>{target_id}</code>)\n"
        f"<i>Xabaringizni yuboring:</i>",
        reply_markup=cancel_kb(),
    )


@router.message(AdminStates.direct_user_message)
async def adm_direct_send_exec(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    if not has_perm(uid, "can_reply"):
        await state.clear()
        await message.answer("⛔ Ruxsat cheklangan.", reply_markup=main_menu_kb(uid))
        return
    data = await state.get_data()
    target_id = data["direct_target_id"]
    target_name = data["direct_target_name"]
    await state.clear()

    try:
        if message.text:
            await message.bot.send_message(
                chat_id=target_id,
                text=(
                    f"📩 <b>Hasanboydan shaxsiy xabar</b>\n\n"
                    f"<blockquote>{html.escape(message.text)}</blockquote>"
                ),
            )
        else:
            await message.bot.send_message(chat_id=target_id, text="📩 <b>Hasanboydan shaxsiy xabar</b>")
            await message.copy_to(chat_id=target_id)
        await message.answer(
            f"✅ <b>Xabar yuborildi!</b>\n\n"
            f"👤 <b>{html.escape(target_name)}</b> (<code>{target_id}</code>)",
            reply_markup=main_menu_kb(uid),
        )
    except TelegramForbiddenError:
        db.set_user_blocked(target_id, True)
        await message.answer(
            f"🚫 <b>{html.escape(target_name)}</b> (<code>{target_id}</code>) botni bloklagan!\n\n"
            f"<i>Bloklaganlar ro'yxatida belgilandi.</i>",
            reply_markup=main_menu_kb(uid),
        )
    except Exception as e:
        await message.answer(
            f"❌ <b>Yuborib bo'lmadi:</b> <code>{html.escape(str(e))}</code>",
            reply_markup=main_menu_kb(uid),
        )


# ---------------- USERS LIST (UNIQUE + ACTIVE + BLOCKED) ----------------
def render_admin_users_view(mode: str = "all", page: int = 0) -> tuple[str, InlineKeyboardMarkup]:
    if mode not in ("all", "active", "blocked"):
        mode = "all"
    stats = db.get_stats()
    users = db.get_users_by_filter(mode)
    per_page = 10
    chunk = users[page * per_page : (page + 1) * per_page]

    mode_titles = {
        "all": ("👥 Barcha unikal foydalanuvchilar", stats["users"]),
        "active": ("🟢 Faol foydalanuvchilar", stats["active_users"]),
        "blocked": ("🚫 Botni bloklaganlar", stats["blocked_users"]),
    }
    title_text, total_in_mode = mode_titles[mode]

    user_rows = []
    for i, u in enumerate(chunk, page * per_page + 1):
        is_blk = bool(u["is_blocked"])
        st_icon = "🚫" if is_blk else "🟢"
        uname = f"@{u['username']}" if u["username"] else "username yo'q"
        extra = f"  •  📱 {u['phone']}" if u["phone"] else (f"  •  ✉️ {u['email']}" if u["email"] else "")
        blk_line = f"\n   ⛔ Bloklagan: <code>{u['blocked_at']}</code>" if (is_blk and u["blocked_at"]) else ""
        user_rows.append(
            f"{st_icon} <b>{i}. {html.escape(u['full_name'])}</b> ({html.escape(uname)})\n"
            f"   🆔 <code>{u['user_id']}</code>{html.escape(extra)}{blk_line}"
        )

    empty_msg = (
        "<i>🎉 Hech kim botni bloklamagan!</i>"
        if mode == "blocked"
        else "<i>Hozircha foydalanuvchilar yo'q.</i>"
    )
    body = "\n\n".join(user_rows) if user_rows else empty_msg
    text = (
        f"<b>{title_text}</b>  •  <code>{total_in_mode} nafar</code>\n\n"
        f"📊 Jami: <b>{stats['users']}</b>  •  🟢 Faol: <b>{stats['active_users']}</b>  •  🚫 Bloklagan: <b>{stats['blocked_users']}</b>\n\n"
        f"<blockquote>{body}</blockquote>"
    )

    tab_row = [
        InlineKeyboardButton(
            text=("• " if mode == "all" else "") + f"👥 Barchasi ({stats['users']})",
            callback_data="adm:users:all:0",
        ),
        InlineKeyboardButton(
            text=("• " if mode == "active" else "") + f"🟢 Faol ({stats['active_users']})",
            callback_data="adm:users:active:0",
        ),
    ]
    blocked_row = [
        InlineKeyboardButton(
            text=("• " if mode == "blocked" else "") + f"🚫 Botni bloklaganlar ({stats['blocked_users']})",
            callback_data="adm:users:blocked:0",
        )
    ]

    kb_rows = [tab_row, blocked_row]
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm:users:{mode}:{page - 1}"))
    if (page + 1) * per_page < len(users):
        nav_row.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm:users:{mode}:{page + 1}"))
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])
    return text, InlineKeyboardMarkup(inline_keyboard=kb_rows)


@router.callback_query(F.data.startswith("adm:users:"))
async def adm_users_list(cb: CallbackQuery) -> None:
    if not (has_perm(cb.from_user.id, "can_view_orders") or is_owner(cb.from_user.id)):
        await cb.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    parts = cb.data.split(":")
    if len(parts) >= 4:
        mode = parts[2]
        page = int(parts[3])
    else:
        mode = "all"
        page = int(parts[2])

    text, kb = render_admin_users_view(mode, page)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        pass
    await cb.answer()


# ---------------- REAL-TIME BOT BLOCK / UNBLOCK TRACKER ----------------
@router.my_chat_member()
async def track_bot_block_status(event: ChatMemberUpdated) -> None:
    """Foydalanuvchi botni bloklagan yoki qayta yoqqan zahoti bazada qayd etadi."""
    if event.chat.type != "private":
        return
    user = event.from_user
    new_status = event.new_chat_member.status
    if new_status in ("kicked", "left"):
        db.set_user_blocked(user.id, True, user.full_name, user.username)
        logger.info("Foydalanuvchi botni blokladi: %s (@%s, ID=%s)", user.full_name, user.username, user.id)
    elif new_status == "member":
        db.set_user_blocked(user.id, False, user.full_name, user.username)
        logger.info("Foydalanuvchi botni blokdan chiqardi: %s (@%s, ID=%s)", user.full_name, user.username, user.id)


# ============================================================
# OWNER-ONLY: ADMIN MANAGEMENT & GRANULAR PERMISSIONS
# ============================================================
@router.callback_query(F.data == "adm:admins")
async def owner_admins_menu(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Adminlarni boshqarish FAQAT bot egasi (Hasanboy) uchun!", show_alert=True)
        return

    admins = db.list_admins()
    rows = [[InlineKeyboardButton(text="➕ Yangi admin qo'shish", callback_data="admp:add")]]
    for a in admins:
        uname = f"@{a['username']}" if a["username"] else str(a["user_id"])
        active_perms = sum(int(a[k]) for k in db.VALID_PERMS)
        rows.append([
            InlineKeyboardButton(
                text=f"🛡️ {a['full_name'][:16]} ({uname}) • {active_perms}/4 huquq",
                callback_data=f"admp:edit:{a['user_id']}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])

    text = (
        f"🛡️ <b>Adminlarni boshqarish</b>\n"
        f"<i>Faqat bot egasi uchun</i>\n\n"
        f"<blockquote>"
        f"👑 <b>Asosiy Ega:</b> Hasanboy (<code>{OWNER_ID}</code>)\n"
        f"🛡️ <b>Qo'shimcha adminlar:</b> {len(admins)} ta"
        f"</blockquote>\n\n"
        f"<i>Huquqlarni sozlash yoki adminlikdan olish uchun adminni tanlang:</i>"
    )
    await cb.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    await cb.answer()


@router.callback_query(F.data == "admp:add")
async def owner_add_admin_start(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    await state.set_state(AdminStates.adding_admin)
    await cb.message.answer(
        "➕ <b>Yangi admin qo'shish</b>\n\n"
        "<blockquote>Qo'shmoqchi bo'lgan foydalanuvchining:\n"
        "• 🆔 <b>Telegram ID</b> raqamini yozing\n"
        "• yoki uning xabarini shu yerga <b>Forward</b> qiling</blockquote>",
        reply_markup=cancel_kb(),
    )
    await cb.answer()


@router.message(AdminStates.adding_admin)
async def owner_add_admin_exec(message: Message, state: FSMContext) -> None:
    if not is_owner(message.from_user.id):
        await state.clear()
        return

    new_id: Optional[int] = None
    new_name = ""
    new_uname = ""

    if message.forward_from:
        new_id = message.forward_from.id
        new_name = message.forward_from.full_name
        new_uname = message.forward_from.username or ""
    else:
        raw = (message.text or "").strip()
        if raw.isdigit():
            new_id = int(raw)
            u = db.get_user(new_id)
            new_name = u["full_name"] if u else f"Admin {new_id}"
            new_uname = u["username"] if u else ""
        else:
            u = db.find_user(raw)
            if u:
                new_id = int(u["user_id"])
                new_name = u["full_name"]
                new_uname = u["username"] or ""

    if not new_id:
        await message.answer("❌ Foydalanuvchi topilmadi.\n<i>Aniq raqamli Telegram ID yuboring yoki xabarini Forward qiling:</i>")
        return

    if new_id == OWNER_ID:
        await state.clear()
        await message.answer("👑 Siz allaqachon asosiy Ega (Super Admin) hisoblanasiz!", reply_markup=main_menu_kb(OWNER_ID))
        return

    db.add_admin(new_id, new_name, new_uname, OWNER_ID)
    await sync_admin_menu_commands(message.bot, new_id, True)
    await state.clear()

    try:
        await message.bot.send_message(
            chat_id=new_id,
            text=(
                "🛡️ <b>Tabriklaymiz!</b>\n\n"
                "<blockquote>Hasanboy sizni <b>Hasanboy | Dev</b> botiga admin qilib tayinladi.\n"
                "Admin panelni ochish uchun /admin buyrug'ini yuboring.</blockquote>"
            ),
            reply_markup=main_menu_kb(new_id),
        )
    except Exception:
        pass

    await message.answer(
        f"✅ <b>Yangi admin qo'shildi!</b>\n\n"
        f"<blockquote>👤 <b>{html.escape(new_name)}</b> (<code>{new_id}</code>)</blockquote>\n\n"
        f"<i>Quyidan uning huquqlarini cheklashingiz yoki sozlashingiz mumkin:</i>",
        reply_markup=admin_detail_kb(new_id),
    )


@router.callback_query(F.data.startswith("admp:edit:"))
async def owner_edit_admin(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    target_id = int(cb.data.split(":")[2])
    adm = db.get_admin(target_id)
    if not adm:
        await cb.answer("❌ Admin topilmadi", show_alert=True)
        return
    uname = f"@{adm['username']}" if adm["username"] else "username yo'q"
    await cb.message.edit_text(
        f"🛡️ <b>Admin sozlamalari</b>\n\n"
        f"<blockquote>"
        f"👤 <b>Ism:</b> {html.escape(adm['full_name'])} ({html.escape(uname)})\n"
        f"🆔 <b>ID:</b> <code>{adm['user_id']}</code>\n"
        f"🕒 <b>Qo'shilgan:</b> <code>{adm['added_at']}</code>"
        f"</blockquote>\n\n"
        f"<i>Huquqni yoqish yoki cheklash uchun tugmalardan foydalaning:</i>",
        reply_markup=admin_detail_kb(target_id),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("admp:toggle:"))
async def owner_toggle_perm(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    _, _, tid_s, perm_key = cb.data.split(":")
    target_id = int(tid_s)
    new_val = db.toggle_admin_perm(target_id, perm_key)
    if new_val is None:
        await cb.answer("❌ Xatolik", show_alert=True)
        return
    await cb.message.edit_reply_markup(reply_markup=admin_detail_kb(target_id))
    status_str = "✅ Yoqildi" if new_val else "🚫 Cheklandi"
    await cb.answer(f"{PERM_LABELS.get(perm_key, perm_key)}: {status_str}")


@router.callback_query(F.data.startswith("admp:restrict:"))
async def owner_restrict_all(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    target_id = int(cb.data.split(":")[2])
    db.restrict_all_perms(target_id)
    await cb.message.edit_reply_markup(reply_markup=admin_detail_kb(target_id))
    await cb.answer("🚫 Barcha huquqlari cheklandi!", show_alert=True)


@router.callback_query(F.data.startswith("admp:grant:"))
async def owner_grant_all(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    target_id = int(cb.data.split(":")[2])
    db.grant_all_perms(target_id)
    await cb.message.edit_reply_markup(reply_markup=admin_detail_kb(target_id))
    await cb.answer("🔓 Barcha huquqlari ochildi!", show_alert=True)


@router.callback_query(F.data.startswith("admp:remove:"))
async def owner_remove_admin(cb: CallbackQuery) -> None:
    if not is_owner(cb.from_user.id):
        await cb.answer("⛔ Faqat Ega uchun!", show_alert=True)
        return
    target_id = int(cb.data.split(":")[2])
    db.remove_admin(target_id)
    await sync_admin_menu_commands(cb.bot, target_id, False)
    try:
        await cb.bot.send_message(
            chat_id=target_id,
            text="ℹ️ Siz <b>Hasanboy | Dev</b> botida adminlikdan olindingiz.",
            reply_markup=main_menu_kb(target_id),
        )
    except Exception:
        pass
    await cb.answer("🗑️ Adminlikdan olindi!", show_alert=True)
    await owner_admins_menu(cb)


# ============================================================
# FALLBACK: ANY DIRECT MESSAGE FROM CLIENT -> FORWARD AS PROPOSAL
# ============================================================
@router.message()
async def fallback_user_message(message: Message, state: FSMContext) -> None:
    user = message.from_user
    db.upsert_user(user.id, user.full_name, user.username)
    text = (message.text or message.caption or "").strip()
    if not text:
        await message.answer("👇 Iltimos, quyidagi menyudan tanlang:", reply_markup=main_menu_kb(user.id))
        return

    # If regular user writes freely, treat it as a live incoming message to Hasanboy!
    if not is_any_admin(user.id):
        uname = f"@{user.username}" if user.username else f"ID: {user.id}"
        await state.update_data(category="💬 Erkin xabar / Savol", order_text=text)
        await finalize_order_submission(message, user, state, "telegram", uname)
    else:
        await message.answer(
            "👑 Admin panelni ochish uchun <b>👑 Admin Panel</b> tugmasini bosing yoki /admin yozing.",
            reply_markup=main_menu_kb(user.id),
        )


USER_COMMANDS = [
    BotCommand(command="start", description="🎄 Bosh sahifa & Menyu"),
    BotCommand(command="newyear", description="❄️ Yangi Yil 2027 & Aksiya"),
    BotCommand(command="order", description="🚀 Taklif / Buyurtma yuborish"),
    BotCommand(command="contact", description="📞 Bog'lanish (Raqam / Email)"),
    BotCommand(command="my", description="📬 Mening murojaatlarim"),
    BotCommand(command="portfolio", description="🌐 Portfolio & Loyihalar"),
]

ADMIN_COMMANDS = [
    BotCommand(command="admin", description="👑 Admin Panel"),
    BotCommand(command="start", description="🔄 Admin Panelni yangilash"),
]


async def sync_admin_menu_commands(bot: Bot, target_user_id: int, is_admin_now: bool) -> None:
    """Faqat adminlar menyusida /admin chiqishi, oddiy foydalanuvchilarda umuman ko'rinmasligi."""
    try:
        scope = BotCommandScopeChat(chat_id=target_user_id)
        if is_admin_now:
            await bot.set_my_commands(ADMIN_COMMANDS, scope=scope)
        else:
            await bot.delete_my_commands(scope=scope)
    except Exception as e:
        logger.debug("Chat %s menyusini yangilashda ogohlantirish: %s", target_user_id, e)


# ============================================================
# STARTUP PROFILE CONFIGURATION & RUNNER
# ============================================================
async def configure_bot_profile(bot: Bot) -> None:
    target_name = "Hasanboy | Dev 👨‍💻"
    target_short = (
        "🎄 Hasanboy Homidjonov — Full-Stack (React, Next.js, TypeScript, Node.js, Python) • 2027 Bayram & Buyurtma boti ✨"
    )
    target_desc = (
        "🎄 Yangi 2027-yilingiz muborak! Men Hasanboy Homidjonovning rasmiy portfolio va aloqa botiman.\n\n"
        "🎁 Bot orqali:\n"
        "• Veb-sayt, React / Next.js va Telegram AI bot buyurtma berish\n"
        "• Yangi yil bayram aksiyasi va bepul konsultatsiya olish\n"
        "• Hamkorlik, reklama yoki ish taklifi yuborish\n"
        "• Hasanboy bilan ikki tomonlama tezkor aloqa qilish mumkin\n\n"
        f"📢 Kanal: @hasanboy_dev\n"
        f"👤 Aloqa: @{OWNER_USERNAME}\n\n"
        f"👇 Boshlash uchun START tugmasini bosing!"
    )

    try:
        cur_name = await bot.get_my_name()
        if cur_name.name != target_name:
            await bot.set_my_name(target_name)
    except Exception as e:
        logger.debug("set_my_name o'tkazib yuborildi: %s", e)

    try:
        cur_short = await bot.get_my_short_description()
        if cur_short.short_description != target_short:
            await bot.set_my_short_description(target_short)
    except Exception as e:
        logger.debug("set_my_short_description o'tkazib yuborildi: %s", e)

    try:
        cur_desc = await bot.get_my_description()
        if cur_desc.description != target_desc:
            await bot.set_my_description(target_desc)
    except Exception as e:
        logger.debug("set_my_description o'tkazib yuborildi: %s", e)

    try:
        # Barcha oddiy foydalanuvchilar uchun (/admin YO'Q!)
        await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
        # Faqat Ega (Hasanboy) va tayinlangan adminlar uchun (/admin BOR!)
        await sync_admin_menu_commands(bot, OWNER_ID, True)
        for adm in db.list_admins():
            await sync_admin_menu_commands(bot, int(adm["user_id"]), True)
        logger.info("Bot profili va shaxsiy menyular muvaffaqiyatli sinxronlandi!")
    except Exception as e:
        logger.warning("Bot menyularini yangilashda ogohlantirish: %s", e)


async def start_health_server() -> None:
    """Render Web Service healthcheck support when PORT env is set."""
    port_str = os.getenv("PORT")
    if not port_str:
        return
    from aiohttp import web

    app = web.Application()
    app.router.add_get("/", lambda _req: web.Response(text="Hasanboy | Dev Bot is running!"))
    app.router.add_get("/health", lambda _req: web.json_response({"ok": True}))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(port_str))
    await site.start()
    logger.info("Healthcheck HTTP server port %s da ishga tushdi.", port_str)


async def main() -> None:
    db.init_db()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    await bot.delete_webhook(drop_pending_updates=True)
    await configure_bot_profile(bot)
    await start_health_server()

    logger.info("Hasanboy | Dev Official Bot (@hasanboy_dev_bot) ishga tushdi! Owner ID: %s", OWNER_ID)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
