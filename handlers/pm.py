"""Proyekt Menejer (PM) handlerlari — MUTLAQ HUQUQ.

MAXFIY HISOBOT TIZIMI: butun router RoleFilter(Role.PM) bilan yopilgan,
shuning uchun hisobotlar boshqa hech kimga ko'rinmaydi.

Hisobot zanjiri (Inline):  Turi  →  Xodim  →  Davr  →  (Oraliq sanalar)
"""
from __future__ import annotations

import random
import string

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import async_session_maker

from database.models import Project

from ai.core import ask_ai
from database.enums import Role
from database.models import User
from keyboards.callbacks import (
    DevPickCB,
    NewProjectCB,
    PmNavCB,
    ProjectAssignCB,
    ProjectChangeDevCB,
    ProjectConfirmDelCB,
    ProjectDeleteCB,
    ProjectEditCB,
    ProjectEditUrlCB,
    ProjectPickCB,
    ReportEmpCB,
    ReportPeriodCB,
    ReportTypeCB,
    RoleSetCB,
    StaffPickCB,
)
from keyboards.inline import (
    developer_pick_kb,
    project_detail_kb,
    project_list_kb,
    report_employees_kb,
    report_period_kb,
    report_type_kb,
    role_pick_kb,
    staff_list_kb,
)
from middlewares.role_filter import RoleFilter
from services import reports
from services.periods import parse_custom_range, resolve_period
from states.states import PmForm, ReportForm

router = Router(name="pm")
router.message.filter(RoleFilter(Role.PM))
router.callback_query.filter(RoleFilter(Role.PM))


# ---------- 1-bosqich: hisobot turini tanlash ----------
@router.message(F.text == "📊 Hisobot olish")
async def report_start(message: Message) -> None:
    await message.answer(
        "🔒 <b>Maxfiy hisobot tizimi</b>\nHisobot turini tanlang:",
        reply_markup=report_type_kb(),
    )


# ---------- 2-bosqich: xodimni tanlash ----------
@router.callback_query(ReportTypeCB.filter())
async def report_choose_employee(cb: CallbackQuery, callback_data: ReportTypeCB,
                                 session: AsyncSession) -> None:
    rtype = callback_data.rtype

    if rtype == "general":
        # Umumiy hisobotda xodim tanlanmaydi — to'g'ridan davrga o'tamiz
        await cb.message.edit_text(
            "📊 <b>Umumiy hisobot</b>\nDavrni tanlang:",
            reply_markup=report_period_kb(rtype, emp_id=0),
        )
        await cb.answer()
        return

    role = Role.OPERATOR.value if rtype == "operator" else Role.DEVELOPER.value
    employees = await reports.list_employees(session, role)
    title = "📞 Operator" if rtype == "operator" else "💻 Dasturchi"

    await cb.message.edit_text(
        f"{title} hisoboti\nXodimni tanlang:",
        reply_markup=report_employees_kb(rtype, employees),
    )
    await cb.answer()


# ---------- 3-bosqich: davrni tanlash ----------
@router.callback_query(ReportEmpCB.filter())
async def report_choose_period(cb: CallbackQuery, callback_data: ReportEmpCB) -> None:
    await cb.message.edit_text(
        "🗓 Davrni tanlang:",
        reply_markup=report_period_kb(callback_data.rtype, callback_data.emp_id),
    )
    await cb.answer()


# ---------- 4-bosqich: hisobotni shakllantirish ----------
@router.callback_query(ReportPeriodCB.filter(F.period == "custom"))
async def report_custom_range(cb: CallbackQuery, callback_data: ReportPeriodCB,
                              state: FSMContext) -> None:
    await state.set_state(ReportForm.waiting_custom_range)
    await state.update_data(rtype=callback_data.rtype, emp_id=callback_data.emp_id)
    await cb.message.answer(
        "📅 Oraliq muddatni yuboring (format: <code>YYYY-MM-DD YYYY-MM-DD</code>)\n"
        "Masalan: <code>2026-07-01 2026-07-10</code>"
    )
    await cb.answer()


@router.callback_query(ReportPeriodCB.filter())
async def report_generate(cb: CallbackQuery, callback_data: ReportPeriodCB,
                          session: AsyncSession) -> None:
    start, end, period_label = resolve_period(callback_data.period)
    await cb.message.edit_text("⏳ Hisobot tayyorlanmoqda...")
    text = await _build_report(session, callback_data.rtype, callback_data.emp_id, start, end, period_label)
    await cb.message.edit_text(text)
    await cb.answer()


@router.message(ReportForm.waiting_custom_range, F.text)
async def report_generate_custom(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    await state.clear()

    parsed = parse_custom_range(message.text)
    if parsed is None:
        await message.answer("⚠️ Noto'g'ri format. Masalan: <code>2026-07-01 2026-07-10</code>")
        return
    start, end, period_label = parsed

    msg = await message.answer("⏳ Hisobot tayyorlanmoqda...")
    text = await _build_report(session, data["rtype"], data["emp_id"], start, end, period_label)
    await msg.edit_text(text)


async def _build_report(session, rtype, emp_id, start, end, period_label) -> str:
    """Xom statistikani yig'adi va AI orqali o'zbekcha tahliliy hisobot yozdiradi."""
    if rtype == "operator":
        raw = await reports.operator_report(session, start, end, emp_id)
    elif rtype == "developer":
        raw = await reports.developer_report(session, start, end, emp_id)
    else:
        raw = await reports.general_report(session, start, end)

    emp_name = "Barcha xodimlar"
    if emp_id:
        emp = await session.get(User, emp_id)
        emp_name = emp.full_name if emp else "—"

    context = f"Davr: {period_label}\nKesim: {emp_name}\n\nRAQAMLI STATISTIKA:\n{raw}"
    prompt = (
        "Quyidagi raqamli statistika asosida qisqa, tushunarli o'zbekcha tahliliy hisobot yoz. "
        "Telegram formatidan (bold, ro'yxat) foydalan. Kuchli va zaif tomonlarni ko'rsat, "
        "faqat berilgan raqamlarga tayan, hech narsa qo'shma."
    )
    ai_text = await ask_ai(prompt, role_context=context)
    return f"🔒 <b>MAXFIY HISOBOT</b> · {period_label}\n👤 {emp_name}\n\n{ai_text}"


# ============================================================================
#  1-VAZIFA: LOYIHA VA ROL BOSHQARUVI (faqat PM) — hammasi tugmalar orqali
# ============================================================================
@router.message(F.text == "👥 Xodimlar")
async def list_staff(message: Message, session: AsyncSession) -> None:
    users = (await session.execute(select(User).order_by(User.role))).scalars().all()
    await message.answer(
        "<b>Xodimlar.</b> Rolni o'zgartirish uchun kishini tanlang:",
        reply_markup=staff_list_kb(users),
    )


@router.callback_query(PmNavCB.filter(F.to == "staff_list"))
async def nav_staff_list(cb: CallbackQuery, session: AsyncSession) -> None:
    users = (await session.execute(select(User).order_by(User.role))).scalars().all()
    await cb.message.edit_text(
        "<b>Xodimlar.</b> Rolni o'zgartirish uchun kishini tanlang:",
        reply_markup=staff_list_kb(users),
    )
    await cb.answer()


@router.callback_query(StaffPickCB.filter())
async def staff_pick(cb: CallbackQuery, callback_data: StaffPickCB, session: AsyncSession) -> None:
    user = await session.get(User, callback_data.user_id)
    if not user:
        await cb.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return
    await cb.message.edit_text(
        f"👤 <b>{user.full_name}</b>\nHozirgi rol: {Role(user.role).label}\n\nYangi rolni tanlang:",
        reply_markup=role_pick_kb(user.id),
    )
    await cb.answer()


@router.callback_query(RoleSetCB.filter())
async def role_set(cb: CallbackQuery, callback_data: RoleSetCB, session: AsyncSession, user: User) -> None:
    target = await session.get(User, callback_data.user_id)
    if not target:
        await cb.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return
    if target.id == user.id and callback_data.role != Role.PM.value:
        await cb.answer(
            "⛔️ O'zingizni PM rolidan chiqara olmaysiz — tizimdan tashqarida qolib ketasiz. "
            "Buni boshqa PM orqali qiling.",
            show_alert=True,
        )
        return
    target.role = callback_data.role
    await session.commit()
    await cb.message.edit_text(
        f"✅ <b>{target.full_name}</b> → {Role(callback_data.role).label}"
    )
    await cb.answer("Rol o'zgartirildi.")


@router.message(F.text == "📁 Loyihalar")
async def list_projects(message: Message, session: AsyncSession) -> None:
    projects = (await session.execute(select(Project))).scalars().all()
    text = "<b>Loyihalar.</b> Ko'rish uchun tanlang, yoki yangisini qo'shing:" if projects else \
        "Loyihalar hali yo'q. Yangisini qo'shing:"
    await message.answer(text, reply_markup=project_list_kb(projects))


@router.callback_query(PmNavCB.filter(F.to == "project_list"))
async def nav_project_list(cb: CallbackQuery, session: AsyncSession) -> None:
    projects = (await session.execute(select(Project))).scalars().all()
    text = "<b>Loyihalar.</b> Ko'rish uchun tanlang, yoki yangisini qo'shing:" if projects else \
        "Loyihalar hali yo'q. Yangisini qo'shing:"
    await cb.message.edit_text(text, reply_markup=project_list_kb(projects))
    await cb.answer()


@router.callback_query(ProjectPickCB.filter())
async def project_pick(cb: CallbackQuery, callback_data: ProjectPickCB, session: AsyncSession) -> None:
    project = await session.get(Project, callback_data.project_id)
    if not project:
        await cb.answer("Loyiha topilmadi.", show_alert=True)
        return
    dev = await session.get(User, project.developer_id) if project.developer_id else None
    cli = await session.get(User, project.client_id) if project.client_id else None
    cli_label = cli.full_name if cli else "— (mijoz hali kod bilan bog'lanmagan)"
    text = (
        f"📁 <b>{project.name}</b>\n\n"
        f"🔑 Mijoz kodi: <code>{project.access_code}</code>\n"
    )
    if project.url:
        text += f"🌐 URL: <a href='{project.url}'>{project.url}</a>\n"
    text += (
        f"👤 Mijoz: {cli_label}\n"
        f"👨‍💻 Dasturchi: {dev.full_name if dev else '— biriktirilmagan'}"
    )
    await cb.message.edit_text(text, reply_markup=project_detail_kb(project.id))
    await cb.answer()


@router.callback_query(ProjectAssignCB.filter())
async def project_assign(cb: CallbackQuery, callback_data: ProjectAssignCB, session: AsyncSession) -> None:
    developers = (await session.execute(
        select(User).where(User.role == Role.DEVELOPER.value, User.is_active.is_(True))
    )).scalars().all()
    if not developers:
        await cb.answer("Hali dasturchi yo'q. Avval 👥 Xodimlar bo'limida rol bering.", show_alert=True)
        return
    await cb.message.edit_text(
        "👨‍💻 Loyihaga biriktiriladigan dasturchini tanlang:",
        reply_markup=developer_pick_kb(callback_data.project_id, developers),
    )
    await cb.answer()


@router.callback_query(DevPickCB.filter())
async def dev_pick(cb: CallbackQuery, callback_data: DevPickCB, session: AsyncSession) -> None:
    project = await session.get(Project, callback_data.project_id)
    developer = await session.get(User, callback_data.developer_id)
    if not project or not developer:
        await cb.answer("Loyiha yoki dasturchi topilmadi.", show_alert=True)
        return
    project.developer_id = developer.id
    await session.commit()
    await cb.message.edit_text(
        f"✅ <b>{project.name}</b> → 👨‍💻 {developer.full_name} ga biriktirildi."
    )
    await cb.answer("Biriktirildi.")


@router.callback_query(NewProjectCB.filter())
async def new_project_start(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(PmForm.waiting_project_name)
    await cb.message.edit_text("✍️ Yangi loyiha nomini yozing (masalan: «Gilam yuvish sexi sayti»):")
    await cb.answer()


async def _generate_access_code(session: AsyncSession) -> str:
    """Loyiha uchun 6 belgili takrorlanmas kod (mijoz botga kiritadi)."""
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(20):
        code = "".join(random.choices(alphabet, k=6))
        exists = await session.scalar(select(Project.id).where(Project.access_code == code))
        if not exists:
            return code
    raise RuntimeError("Takrorlanmas kod generatsiya qilib bo'lmadi")


@router.message(PmForm.waiting_project_name, F.text)
async def new_project_get_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("⚠️ Nomi bo'sh bo'lishi mumkin emas.")
        return
    await state.update_data(project_name=name)
    await state.set_state(PmForm.waiting_project_url)
    await message.answer("🌐 Sayti URL'i kiriting (masalan: https://example.com)\n<i>yoki /skip bosing:</i>")


@router.message(PmForm.waiting_project_url)
async def new_project_finish(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    await state.clear()

    name = data["project_name"]
    url = None

    if message.text and message.text != "/skip":
        url = message.text.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

    code = await _generate_access_code(session)
    project = Project(name=name, access_code=code, url=url)
    session.add(project)
    await session.commit()
    await session.refresh(project)

    await message.answer(
        f"✅ Loyiha yaratildi: <b>{project.name}</b>\n\n"
        f"🔑 Mijoz uchun kod: <code>{code}</code>\n"
        + (f"🌐 URL: <code>{project.url}</code>\n" if project.url else "")
        + "\n<i>Shu kodni mijozga bering — u botga kiritib murojaat yoza boshlaydi.</i>\n\n"
        "Dasturchi biriktirish uchun 📁 Loyihalar bo'limidan shu loyihani tanlang."
    )


# ============================================================================
#  LOYIHANI TAHRIRLASH / O'CHIRISH / BOSHQA DASTURCHI BIRIKTIRISH
# ============================================================================
@router.callback_query(ProjectEditCB.filter())
async def project_edit_start(cb: CallbackQuery, callback_data: ProjectEditCB, state: FSMContext) -> None:
    await state.set_state(PmForm.waiting_edit_name)
    await state.update_data(project_id=callback_data.project_id)
    await cb.message.edit_text("✏️ Yangi nomni yozing:")
    await cb.answer()


@router.message(PmForm.waiting_edit_name, F.text)
async def project_edit_finish(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    await state.clear()

    project = await session.get(Project, data["project_id"])
    if not project:
        await message.answer("⚠️ Loyiha topilmadi.")
        return

    new_name = message.text.strip()
    if not new_name:
        await message.answer("⚠️ Nomi bo'sh bo'lishi mumkin emas.")
        return

    project.name = new_name
    await session.commit()
    await message.answer(f"✅ Loyiha nomi o'zgartirildi: <b>{project.name}</b>")


@router.callback_query(ProjectEditUrlCB.filter())
async def project_edit_url_start(cb: CallbackQuery, callback_data: ProjectEditUrlCB, state: FSMContext) -> None:
    await state.set_state(PmForm.waiting_edit_url)
    await state.update_data(project_id=callback_data.project_id)
    await cb.message.edit_text("🌐 Yangi URL'i kiriting:\n<i>yoki /skip bosing url'i o'chirish uchun</i>")
    await cb.answer()


@router.message(PmForm.waiting_edit_url, F.text)
async def project_edit_url_finish(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    await state.clear()

    project = await session.get(Project, data["project_id"])
    if not project:
        await message.answer("⚠️ Loyiha topilmadi.")
        return

    if message.text == "/skip":
        project.url = None
        await session.commit()
        await message.answer("✅ URL o'chirildi.")
    else:
        url = message.text.strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        project.url = url
        await session.commit()
        await message.answer(f"✅ URL o'zgartirildi: <code>{project.url}</code>")


@router.callback_query(ProjectDeleteCB.filter())
async def project_delete_confirm(cb: CallbackQuery, callback_data: ProjectDeleteCB) -> None:
    project = None
    async with async_session_maker() as s:
        project = await s.get(Project, callback_data.project_id)

    if not project:
        await cb.answer("Loyiha topilmadi.", show_alert=True)
        return

    await cb.message.edit_text(
        f"⚠️ <b>{project.name}</b> ni haqiqatan o'chirasizmi?\n"
        "Bu amalni qaytarib bo'lmaydi.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="🗑️ Ha, o'chirish",
                callback_data=ProjectConfirmDelCB(project_id=callback_data.project_id).pack()
            )],
            [InlineKeyboardButton(
                text="❌ Yo'q, qaytish",
                callback_data=ProjectPickCB(project_id=callback_data.project_id).pack()
            )],
        ])
    )
    await cb.answer()


@router.callback_query(ProjectConfirmDelCB.filter())
async def project_delete_finish(cb: CallbackQuery, callback_data: ProjectConfirmDelCB,
                                session: AsyncSession) -> None:
    project = await session.get(Project, callback_data.project_id)
    if not project:
        await cb.answer("Loyiha topilmadi.", show_alert=True)
        return

    name = project.name
    await session.delete(project)
    await session.commit()

    projects = (await session.execute(select(Project))).scalars().all()
    await cb.message.edit_text(f"✅ <b>{name}</b> o'chirildi.")
    await cb.answer()


@router.callback_query(ProjectChangeDevCB.filter())
async def project_change_dev(cb: CallbackQuery, callback_data: ProjectChangeDevCB,
                             session: AsyncSession) -> None:
    project = await session.get(Project, callback_data.project_id)
    if not project:
        await cb.answer("Loyiha topilmadi.", show_alert=True)
        return

    if not project.developer_id:
        await cb.answer("Hali dasturchi biriktirilmagan.", show_alert=True)
        return

    developers = (await session.execute(
        select(User).where(User.role == Role.DEVELOPER.value, User.is_active.is_(True))
    )).scalars().all()

    if not developers or len(developers) < 2:
        await cb.answer("Almashtirib berish uchun kamida 2 dasturchi kerak.", show_alert=True)
        return

    await cb.message.edit_text(
        "👨‍💻 Yangi dasturchini tanlang:",
        reply_markup=developer_pick_kb(callback_data.project_id, developers),
    )
    await cb.answer()
