"""
Hasanboy | Dev — Rasmiy Portfolio, Buyurtma & Ikki Tomonlama Aloqa Boti
Aiogram 3.x + SQLite + Granular Owner/Admin Permissions + Deep-Link Routing
"""
import asyncio
import html
import logging
import os
import re
from pathlib import Path
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    CallbackQuery,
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
PROFILE_PHOTO_PATH = BASE_DIR.parent / "images" / "hasanboy-pro.jpg"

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
    "order_web": "🌐 Veb-sayt / Landing / Portfolio",
    "order_landing": "🌐 Veb-sayt / Landing / Portfolio",
    "order_bot": "🤖 Telegram Bot & AI Avtomatizatsiya",
    "order_fullstack": "⚛️ Full-Stack / React / Next.js Platforma",
    "order_backend": "⚙️ Node.js / Python / Backend & Server",
    "collab": "📢 Hamkorlik & Reklama Taklifi",
    "consult": "💬 Bepul Konsultatsiya & Texnik Reja",
    "contact": "📞 Bog'lanish So'rovi",
}

ORDER_CATEGORIES = [
    ("cat_web", "🌐 Veb-sayt / Landing / Portfolio"),
    ("cat_bot", "🤖 Telegram Bot & AI Avtomatizatsiya"),
    ("cat_fullstack", "⚛️ Full-Stack / React / Next.js"),
    ("cat_backend", "⚙️ Node.js / Python / Backend"),
    ("cat_collab", "📢 Hamkorlik / Reklama Taklifi"),
    ("cat_other", "💡 Boshqa taklif / Savol"),
]

CATEGORY_MAP = dict(ORDER_CATEGORIES)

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


# ============================================================
# KEYBOARDS
# ============================================================
def main_menu_kb(user_id: int) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text="📝 Taklif / Buyurtma yuborish")],
        [
            KeyboardButton(text="📞 Bog'lanish (Raqam / Email)"),
            KeyboardButton(text="💬 Hasanboyga yozish"),
        ],
        [
            KeyboardButton(text="📬 Mening murojaatlarim"),
            KeyboardButton(text="🌐 Portfolio & Kanal"),
        ],
    ]
    if is_any_admin(user_id):
        rows.append([KeyboardButton(text="👑 Admin Panel")])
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
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"ordercat:{key}")]
        for key, label in ORDER_CATEGORIES
    ]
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
            [InlineKeyboardButton(text="📝 Hozir buyurtma / taklif yuborish", callback_data="start_order_flow")],
        ]
    )


def admin_panel_kb(user_id: int) -> InlineKeyboardMarkup:
    stats = db.get_stats()
    rows = []
    if has_perm(user_id, "can_view_orders"):
        rows.append([
            InlineKeyboardButton(
                text=f"🆕 O'qilmaganlar ({stats['unread']})",
                callback_data="adm:orders:unread",
            ),
            InlineKeyboardButton(
                text=f"⏳ Qilinmaganlar ({stats['active']})",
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
                callback_data="adm:users:0",
            )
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


def order_action_kb(order_id: int, status: str, viewer_id: int, back_mode: Optional[str] = None) -> InlineKeyboardMarkup:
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

    if back_mode:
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
def format_order_card(order) -> str:
    status_badges = {
        "unread": "🆕 O'QILMAGAN (YANGI)",
        "pending": "⏳ JARAYONDA (QILINMAGAN)",
        "done": "✅ BAJARILGAN (ARXIV)",
    }
    badge = status_badges.get(order["status"], order["status"])
    uname = f"@{order['username']}" if order["username"] else "username yo'q"
    contact_icons = {"phone": "📱 Telefon", "telegram": "✈️ Telegram", "email": "✉️ Email"}
    c_label = contact_icons.get(order["contact_type"], "📞 Aloqa")
    reply_block = ""
    if order["admin_reply"]:
        reply_block = f"\n\n💬 <b>Oxirgi javob:</b>\n<i>{html.escape(order['admin_reply'])}</i>"

    return (
        f"📌 <b>Murojaat #{order['id']}</b>  •  {badge}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📂 <b>Yo'nalish:</b> {html.escape(order['category'])}\n"
        f"👤 <b>Mijoz:</b> {html.escape(order['user_name'])} ({html.escape(uname)})\n"
        f"🆔 <b>ID:</b> <code>{order['user_id']}</code>\n"
        f"{c_label}: <code>{html.escape(order['contact_value'])}</code>\n"
        f"🕒 <b>Vaqt:</b> {order['created_at']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 <b>Xabar / Taklif:</b>\n{html.escape(order['message'])}"
        f"{reply_block}"
    )


def format_admin_home_text(user_id: int) -> str:
    stats = db.get_stats()
    role_label = "👑 Ega (Super Admin)" if is_owner(user_id) else "🛡️ Tayinlangan Admin"
    return (
        f"<b>👑 HASANBOY | DEV — ADMIN PANEL</b>\n"
        f"Rolingiz: <b>{role_label}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Jami foydalanuvchilar: <b>{stats['users']}</b>\n"
        f"🆕 O'qilmagan buyurtmalar: <b>{stats['unread']}</b>\n"
        f"⏳ Qilinmagan (jarayonda): <b>{stats['active']}</b>\n"
        f"✅ Bajarilgan (arxiv): <b>{stats['done']}</b>\n"
        f"🛡️ Qo'shimcha adminlar: <b>{stats['admins']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"<i>💡 Eslatma: Bajarilgan deb belgilangan buyurtmalar aktiv ro'yxatdan chiqib, arxivga o'tadi.</i>"
    )


# ============================================================
# START & MAIN USER COMMANDS
# ============================================================
@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    db.upsert_user(user.id, user.full_name, user.username)

    payload = (command.args or "").strip().lower()
    if payload in DEEPLINK_CATEGORIES:
        chosen_cat = DEEPLINK_CATEGORIES[payload]
        if payload == "contact":
            await state.set_state(QuickContactStates.entering_contact)
            await message.answer(
                f"👋 Salom, <b>{html.escape(user.first_name)}</b>!\n\n"
                f"📞 <b>Hasanboy bilan bog'lanish so'rovi</b>\n"
                f"Iltimos, siz bilan aloqaga chiqishimiz uchun <b>telefon raqamingizni</b> (pastdagi tugma orqali), "
                f"<b>Telegram @username</b> yoki <b>Email</b> manzilingizni yuboring:",
                reply_markup=phone_share_kb(),
            )
            return

        await state.update_data(category=chosen_cat)
        await state.set_state(OrderStates.entering_message)
        await message.answer(
            f"👋 Salom, <b>{html.escape(user.first_name)}</b>!\n\n"
            f"📂 Tanlangan yo'nalish: <b>{chosen_cat}</b>\n\n"
            f"📝 Loyihangiz, taklifingiz yoki savolingiz haqida batafsil yozib yuboring "
            f"(muddat, funksiyalar yoki byudjetni ham yozishingiz mumkin):",
            reply_markup=cancel_kb(),
        )
        return

    welcome_caption = (
        f"👋 <b>Assalomu alaykum, {html.escape(user.first_name)}!</b>\n\n"
        f"Men <b>Hasanboy Homidjonov</b>ning rasmiy portfolio va aloqa botiman.\n"
        f"💻 <i>Full-Stack Developer • React / Next.js • TypeScript • Node.js • Python &amp; AI Bots</i>\n\n"
        f"🚀 <b>Bu bot orqali nimalar qila olasiz?</b>\n"
        f"• Istalgan veb-sayt, React platforma yoki Telegram AI bot buyurtma berish\n"
        f"• Hamkorlik, reklama yoki ish taklifi yuborish\n"
        f"• Telefon raqam, Telegram yoki Email qoldirib bog'lanish\n"
        f"• Murojaatingiz holatini kuzatish va Hasanboydan to'g'ridan-to'g'ri javob olish\n\n"
        f"🌐 <b>Portfolio:</b> <a href=\"{PORTFOLIO_URL}\">Havola ↗</a>\n"
        f"📢 <b>Kanal:</b> <a href=\"{CHANNEL_URL}\">{CHANNEL_NAME}</a> (@hasanboy_dev)  •  👤 <b>@{OWNER_USERNAME}</b>\n\n"
        f"👇 Quyidagi menyudan kerakli bo'limni tanlang:"
    )

    if PROFILE_PHOTO_PATH.exists():
        await message.answer_photo(
            photo=FSInputFile(PROFILE_PHOTO_PATH),
            caption=welcome_caption,
            reply_markup=main_menu_kb(user.id),
        )
    else:
        await message.answer(welcome_caption, reply_markup=main_menu_kb(user.id))


@router.message(F.text == "❌ Bekor qilish")
async def cancel_any_state(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("↩️ Amal bekor qilindi. Asosiy menyudasiz.", reply_markup=main_menu_kb(message.from_user.id))


@router.message(Command("portfolio"))
@router.message(F.text == "🌐 Portfolio & Kanal")
async def show_portfolio(message: Message) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    text = (
        f"🌐 <b>Hasanboy Homidjonov — Rasmiy Portfolio</b>\n\n"
        f"• <b>Stack:</b> React 19, Next.js 15, TypeScript, Node.js, Python (FastAPI, Aiogram), PostgreSQL, MySQL, Docker\n"
        f"• <b>Loyihalar:</b> Blogify (React Admin), SutHACCP IoT, Writing Master AI, SmartHR AI, FileMaster Bot va 20+ jonli loyihalar\n"
        f"• <b>Kanal:</b> <a href=\"{CHANNEL_URL}\">{CHANNEL_NAME}</a> (@hasanboy_dev • 2,700+ obunachi)\n"
        f"• <b>Aloqa:</b> @{OWNER_USERNAME} | +998 77 459 77 50"
    )
    await message.answer(text, reply_markup=portfolio_links_kb())


# ============================================================
# ORDER / PROPOSAL SUBMISSION FLOW
# ============================================================
@router.message(Command("order"))
@router.message(F.text == "📝 Taklif / Buyurtma yuborish")
async def start_order_cmd(message: Message, state: FSMContext) -> None:
    db.upsert_user(message.from_user.id, message.from_user.full_name, message.from_user.username)
    await state.clear()
    await state.set_state(OrderStates.choosing_category)
    await message.answer(
        "📝 <b>Yangi taklif yoki buyurtma yuborish</b>\n\n"
        "Qaysi yo'nalish bo'yicha murojaat qilyapsiz? Tanlang:",
        reply_markup=categories_kb(),
    )


@router.callback_query(F.data == "start_order_flow")
async def start_order_cb(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(OrderStates.choosing_category)
    await cb.message.answer(
        "📝 <b>Yangi taklif yoki buyurtma yuborish</b>\n\nYo'nalishni tanlang:",
        reply_markup=categories_kb(),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("ordercat:"))
async def pick_order_category(cb: CallbackQuery, state: FSMContext) -> None:
    key = cb.data.split(":", 1)[1]
    if key == "cancel":
        await state.clear()
        await cb.message.edit_text("❌ Buyurtma yuborish bekor qilindi.")
        await cb.answer()
        return

    category = CATEGORY_MAP.get(key, "💡 Boshqa taklif")
    await state.update_data(category=category)
    await state.set_state(OrderStates.entering_message)
    await cb.message.edit_text(
        f"📂 Yo'nalish: <b>{category}</b>\n\n"
        f"📝 Endi taklifingiz yoki buyurtmangiz tafsilotlarini yozib yuboring:"
    )
    await cb.message.answer("👇 Xabaringizni yozing:", reply_markup=cancel_kb())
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
        "📞 <b>Siz bilan qaysi usulda bog'lanaylik?</b>\n"
        "Telefon raqam, Telegram @username yoki Email manzilingizni tanlang:",
        reply_markup=contact_method_kb(),
    )


@router.callback_query(F.data.startswith("cmethod:"))
async def pick_contact_method(cb: CallbackQuery, state: FSMContext) -> None:
    method = cb.data.split(":", 1)[1]
    if method == "cancel":
        await state.clear()
        await cb.message.edit_text("❌ Bekor qilindi.")
        await cb.message.answer("Asosiy menyu:", reply_markup=main_menu_kb(cb.from_user.id))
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
        await cb.message.edit_text("✈️ Sizda Telegram username o'rnatilmagan ekan. Iltimos, Telegram @username yoki telefon raqamingizni yozing:")
        await cb.answer()
        return

    await state.set_state(OrderStates.entering_contact_value)
    if method == "phone":
        await cb.message.edit_text("📱 Telefon raqamingizni yuboring (masalan: <code>+998 90 123 45 67</code>) yoki pastdagi tugmani bosing:")
        await cb.message.answer("👇 Tugmani bosing yoki raqam yozing:", reply_markup=phone_share_kb())
    elif method == "email":
        await cb.message.edit_text("✉️ Email manzilingizni yozib yuboring (masalan: <code>name@gmail.com</code>):")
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
            await message.answer("⚠️ Email manzili noto'g'ri formatda. Masalan: <code>ali@gmail.com</code>")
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

    # Confirm to client
    await target_msg.answer(
        f"✅ <b>Murojaatingiz muvaffaqiyatli yuborildi!</b>\n\n"
        f"📌 <b>Murojaat raqami:</b> #{order_id}\n"
        f"📂 <b>Yo'nalish:</b> {html.escape(category)}\n"
        f"📞 <b>Aloqa:</b> <code>{html.escape(contact_value)}</code>\n\n"
        f"Hasanboy tez orada murojaatingizni ko'rib chiqib, shu bot orqali yoki qoldirgan aloqa manzilingizga javob beradi! 🚀",
        reply_markup=main_menu_kb(user.id),
    )

    # Notify Hasanboy (Owner) + permitted Admins
    order = db.get_order(order_id)
    if order:
        bot = target_msg.bot
        notif_text = "🔔 <b>YANGI MUROJAAT / BUYURTMA KELDI!</b>\n\n" + format_order_card(order)
        for admin_id in get_notify_recipients():
            try:
                await bot.send_message(
                    chat_id=admin_id,
                    text=notif_text,
                    reply_markup=order_action_kb(order_id, order["status"], admin_id),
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
        "📱 Pastdagi tugma orqali telefon raqamingizni ulashing yoki <b>raqam / @username / email</b> yozib yuboring:",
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
            await message.answer("⚠️ Iltimos, telefon raqam, @username yoki email yuboring.")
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
        "📝 Qisqacha nima masala bo'yicha bog'lanmoqchisiz? Yozib yuboring:",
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
        "Xabaringizni yozib yuboring — bot uni darhol Hasanboyga yetkazadi va javobi ham shu yerga keladi:",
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
def _clean_cat_title(cat: str) -> str:
    """Remove leading emoji from category to avoid double emojis."""
    parts = cat.split(" ", 1)
    if len(parts) == 2 and not parts[0][0].isalnum():
        return parts[1].strip()
    return cat.strip()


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
            "📭 <b>Mening murojaatlarim</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Sizda hali yuborilgan buyurtma yoki takliflar yo'q.\n\n"
            "👇 Quyidagi tugma orqali birinchi murojaatingizni yuborishingiz mumkin:"
        )
        return text, kb

    header = (
        f"📬 <b>MENING MUROJAATLARIM</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 Jami: <b>{total_cnt}</b>  •  ⏳ Jarayonda: <b>{active_cnt}</b>  •  ✅ Bajarilgan: <b>{done_cnt}</b>\n"
        f"<i>{section_label}</i>\n"
    )

    if not shown:
        return header + "\n<i>Bu bo'limda hozircha murojaat yo'q.</i>", kb

    status_ui = {
        "unread": ("🟡", "KO'RIB CHIQILMOQDA"),
        "pending": ("🔵", "JARAYONDA (KO'RILDI)"),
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
            reply_part = f"\n💬 <b>Hasanboy javobi:</b> <i>{html.escape(rep_snip)}</i>"

        card = (
            f"<blockquote>"
            f"<b>#{o['id']}</b>  |  {icon} <b>{label}</b>\n"
            f"📌 <b>{html.escape(cat_clean)}</b>\n"
            f"📝 {html.escape(snippet)}"
            f"{reply_part}\n"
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
            f"<b>{titles.get(mode, 'Buyurtmalar')}</b>\n\n🎉 Hozircha bu bo'limda buyurtma yo'q!",
            reply_markup=empty_kb,
        )
        await cb.answer()
        return

    kb_rows = []
    for o in orders:
        icon = "🆕" if o["status"] == "unread" else ("⏳" if o["status"] == "pending" else "✅")
        short_name = (o["user_name"] or "Mijoz")[:16]
        short_cat = o["category"].split(" ", 1)[-1][:18]
        kb_rows.append([
            InlineKeyboardButton(
                text=f"{icon} #{o['id']} | {short_name} — {short_cat}",
                callback_data=f"ord:view:{o['id']}:{mode}",
            )
        ])
    kb_rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])

    await cb.message.edit_text(
        f"<b>{titles.get(mode, 'Buyurtmalar')}</b> ({len(orders)} ta)\n\n"
        f"Batafsil ko'rish, bajarildi deb belgilash yoki javob yozish uchun birini tanlang:",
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
                    f"🎉 <b>BUYURTMANGIZ BAJARILDI!</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"<blockquote>"
                    f"<b>#{order_id}</b>  |  ✅ <b>BAJARILGAN</b>\n"
                    f"📌 <b>{html.escape(cat_clean)}</b>\n"
                    f"📝 {html.escape(snippet)}\n"
                    f"🏁 Yakunlangan: <code>{order['updated_at']}</code>"
                    f"</blockquote>\n"
                    f"Hamkorlik uchun katta rahmat! Yana loyiha yoki savol bo'lsa bemalol murojaat qiling 🚀"
                ),
                reply_markup=done_kb,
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
        f"✉️ <b>Murojaat #{order_id} egasiga ({html.escape(order['user_name'])}) javob yozing:</b>\n"
        f"<i>Matn, rasm yoki fayl yuborishingiz mumkin.</i>",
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
        header = f"📩 <b>Hasanboy sizning #{order_id} murojaatingizga javob yubordi:</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        if message.text:
            await message.bot.send_message(chat_id=target_uid, text=header + html.escape(message.text))
        else:
            await message.bot.send_message(chat_id=target_uid, text=header.strip())
            await message.copy_to(chat_id=target_uid)
        db.save_order_reply(order_id, reply_text, uid)
        await message.answer(
            f"✅ Javobingiz mijozga (<code>{target_uid}</code>) muvaffaqiyatli yuborildi!",
            reply_markup=main_menu_kb(uid),
        )
    except Exception as e:
        await message.answer(
            f"❌ Mijozga yuborib bo'lmadi (botni bloklagan bo'lishi mumkin): <code>{html.escape(str(e))}</code>",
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
        f"📢 <b>Hammaga xabar yuborish (Broadcast)</b>\n"
        f"Jami qabul qiluvchilar: <b>{total}</b> nafar foydalanuvchi.\n\n"
        f"Yubormoqchi bo'lgan xabaringizni kiriting (matn, rasm, video yoki fayl):",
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
    progress_msg = await message.answer(f"⏳ Xabar yuborilmoqda... (0 / {len(users)})")

    for idx, u in enumerate(users, 1):
        try:
            await message.copy_to(chat_id=u["user_id"])
            sent += 1
        except Exception:
            failed += 1
        if idx % 20 == 0:
            await asyncio.sleep(0.6)

    await progress_msg.edit_text(
        f"📢 <b>Broadcast yakunlandi!</b>\n\n"
        f"✅ Muvaffaqiyatli yuborildi: <b>{sent}</b>\n"
        f"❌ Yuborilmadi (bloklagan): <b>{failed}</b>"
    )
    await message.answer("Asosiy menyu:", reply_markup=main_menu_kb(uid))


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
        "🎯 <b>Aniq foydalanuvchiga xabar yuborish</b>\n\n"
        "Ro'yxatdan tanlang yoki foydalanuvchining <b>Telegram ID</b> yoxud <b>@username</b> ini yozib yuboring:",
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
        f"✉️ <b>{html.escape(name)}</b> (<code>{target_id}</code>) uchun xabaringizni yuboring (matn/rasm/fayl):",
        reply_markup=cancel_kb(),
    )
    await cb.answer()


@router.message(AdminStates.direct_user_target)
async def adm_direct_target_typed(message: Message, state: FSMContext) -> None:
    q = (message.text or "").strip()
    if not q:
        await message.answer("⚠️ Telegram ID yoki @username kiriting.")
        return
    found = db.find_user(q)
    if found:
        target_id = int(found["user_id"])
        name = found["full_name"]
    elif q.isdigit():
        target_id = int(q)
        name = f"ID {target_id}"
    else:
        await message.answer("❌ Foydalanuvchi topilmadi. Aniq Telegram ID yoki botga kirgan @username kiriting:")
        return

    await state.set_state(AdminStates.direct_user_message)
    await state.update_data(direct_target_id=target_id, direct_target_name=name)
    await message.answer(
        f"✉️ <b>{html.escape(name)}</b> (<code>{target_id}</code>) uchun xabaringizni yuboring:",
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
        header = "📩 <b>Hasanboydan shaxsiy xabar:</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        if message.text:
            await message.bot.send_message(chat_id=target_id, text=header + html.escape(message.text))
        else:
            await message.bot.send_message(chat_id=target_id, text=header.strip())
            await message.copy_to(chat_id=target_id)
        await message.answer(
            f"✅ Xabar <b>{html.escape(target_name)}</b> (<code>{target_id}</code>) ga yuborildi!",
            reply_markup=main_menu_kb(uid),
        )
    except Exception as e:
        await message.answer(
            f"❌ Yuborib bo'lmadi: <code>{html.escape(str(e))}</code>",
            reply_markup=main_menu_kb(uid),
        )


# ---------------- USERS LIST ----------------
@router.callback_query(F.data.startswith("adm:users:"))
async def adm_users_list(cb: CallbackQuery) -> None:
    if not (has_perm(cb.from_user.id, "can_view_orders") or is_owner(cb.from_user.id)):
        await cb.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    page = int(cb.data.split(":")[2])
    per_page = 12
    all_users = db.get_all_users()
    chunk = all_users[page * per_page : (page + 1) * per_page]

    lines = [f"👥 <b>Foydalanuvchilar ro'yxati</b> (Jami: {len(all_users)})\n"]
    for i, u in enumerate(chunk, page * per_page + 1):
        uname = f"@{u['username']}" if u["username"] else "—"
        extra = f" | 📱 {u['phone']}" if u["phone"] else (f" | ✉️ {u['email']}" if u["email"] else "")
        lines.append(f"{i}. <b>{html.escape(u['full_name'])}</b> ({html.escape(uname)}) — <code>{u['user_id']}</code>{html.escape(extra)}")

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Oldingi", callback_data=f"adm:users:{page - 1}"))
    if (page + 1) * per_page < len(all_users):
        nav_row.append(InlineKeyboardButton(text="Keyingi ➡️", callback_data=f"adm:users:{page + 1}"))
    kb_rows = []
    if nav_row:
        kb_rows.append(nav_row)
    kb_rows.append([InlineKeyboardButton(text="⬅️ Admin Panel", callback_data="adm:home")])

    await cb.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))
    await cb.answer()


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
        f"🛡️ <b>Adminlarni Boshqarish (Faqat Ega)</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👑 Asosiy Ega: <b>Hasanboy</b> (<code>{OWNER_ID}</code>)\n"
        f"🛡️ Qo'shimcha adminlar: <b>{len(admins)}</b> ta\n\n"
        f"<i>Har bir adminning huquqlarini alohida cheklashingiz yoki adminlikdan olishingiz mumkin:</i>"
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
        "Qo'shmoqchi bo'lgan odamning <b>Telegram ID</b> raqamini yozing "
        "yoki uning birorta xabarini shu yerga <b>Forward</b> qiling:",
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
        await message.answer("❌ Foydalanuvchi topilmadi. Aniq raqamli Telegram ID yuboring yoki xabarini Forward qiling:")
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
                "🛡️ <b>Tabriklaymiz!</b>\n"
                "Hasanboy sizni <b>Hasanboy | Dev</b> botiga admin qilib tayinladi.\n"
                "Admin panelni ochish uchun /admin buyrug'ini yuboring."
            ),
            reply_markup=main_menu_kb(new_id),
        )
    except Exception:
        pass

    await message.answer(
        f"✅ <b>{html.escape(new_name)}</b> (<code>{new_id}</code>) admin qilib qo'shildi!\n"
        f"Quyidan uning huquqlarini cheklashingiz yoki sozlashingiz mumkin:",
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
    uname = f"@{adm['username']}" if adm["username"] else "yo'q"
    await cb.message.edit_text(
        f"🛡️ <b>Admin Sozlamalari</b>\n"
        f"👤 Ism: <b>{html.escape(adm['full_name'])}</b> ({html.escape(uname)})\n"
        f"🆔 ID: <code>{adm['user_id']}</code>\n"
        f"🕒 Qo'shilgan: {adm['added_at']}\n\n"
        f"<i>Huquqni yoqish/cheklash uchun tugmani bosing:</i>",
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
    BotCommand(command="start", description="🏠 Bosh sahifa & Menyu"),
    BotCommand(command="order", description="📝 Taklif / Buyurtma yuborish"),
    BotCommand(command="contact", description="📞 Bog'lanish (Raqam / Email)"),
    BotCommand(command="my", description="📬 Mening murojaatlarim"),
    BotCommand(command="portfolio", description="🌐 Portfolio & Loyihalar"),
]

ADMIN_COMMANDS = USER_COMMANDS + [
    BotCommand(command="admin", description="👑 Admin Panel"),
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
    try:
        await bot.set_my_name("Hasanboy | Dev 👨‍💻")
        await bot.set_my_short_description(
            "Hasanboy Homidjonov — Full-Stack (React, Next.js, TypeScript, Node.js, Python) • Buyurtma & Aloqa boti 🚀"
        )
        await bot.set_my_description(
            "👋 Salom! Men Hasanboy Homidjonovning rasmiy portfolio va buyurtma botiman.\n\n"
            "🚀 Nimalar qila olasiz:\n"
            "• Veb-sayt, React / Next.js platforma yoki Telegram AI bot buyurtma berish\n"
            "• Hamkorlik, reklama yoki istalgan taklif yuborish\n"
            "• Telefon raqam, Telegram yoki Email qoldirib bog'lanish\n"
            "• Hasanboy bilan ikki tomonlama tezkor aloqa\n\n"
            f"🌐 Portfolio: {PORTFOLIO_URL}\n"
            f"📢 Kanal: @hasanboy_dev • 👤 @{OWNER_USERNAME}"
        )
        # Barcha oddiy foydalanuvchilar uchun (/admin YO'Q!)
        await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
        # Faqat Ega (Hasanboy) va tayinlangan adminlar uchun (/admin BOR!)
        await sync_admin_menu_commands(bot, OWNER_ID, True)
        for adm in db.list_admins():
            await sync_admin_menu_commands(bot, int(adm["user_id"]), True)
        logger.info("Bot profili (ism, bio, tavsif, shaxsiy menyular) muvaffaqiyatli yangilandi!")
    except Exception as e:
        logger.warning("Bot profilini yangilashda ogohlantirish: %s", e)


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
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    await bot.delete_webhook(drop_pending_updates=True)
    await configure_bot_profile(bot)
    await start_health_server()

    logger.info("Hasanboy | Dev Official Bot (@hasanboy_dev_bot) ishga tushdi! Owner ID: %s", OWNER_ID)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
