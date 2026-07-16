"""Inline klaviaturalar."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.enums import LeadStatus, Role
from keyboards.callbacks import (
    DevPickCB,
    LeadCB,
    NewProjectCB,
    PmNavCB,
    ProjectAssignCB,
    ProjectChangeDevCB,
    ProjectConfirmDelCB,
    ProjectDeleteCB,
    ProjectEditCB,
    ProjectEditUrlCB,
    ProjectPickCB,
    ReminderCB,
    ReportEmpCB,
    ReportPeriodCB,
    ReportTypeCB,
    RoleSetCB,
    StaffPickCB,
    TaskCB,
)


# ============ DASTURCHI ============
def task_actions_kb(task_id: int, status: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if status == "new":
        b.button(text="⏳ Jarayonga olish", callback_data=TaskCB(action="start", task_id=task_id))
    elif status == "in_progress":
        b.button(text="✅ Tugatildi", callback_data=TaskCB(action="done", task_id=task_id))
    return b.as_markup()


# ============ OPERATOR ============
def lead_status_kb(lead_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for st in (LeadStatus.INTERESTED, LeadStatus.THINKING, LeadStatus.NO_ANSWER, LeadStatus.REJECTED):
        b.button(
            text=st.label,
            callback_data=LeadCB(action="set_status", lead_id=lead_id, status=st.value),
        )
    b.adjust(2)
    return b.as_markup()


def reminder_kb(lead_id: int) -> InlineKeyboardMarkup:
    """"Ko'tarmadi" — eslatma vaqtini so'rash (QAT'IY QOIDA)."""
    b = InlineKeyboardBuilder()
    for label, hrs in (("1 soatdan keyin", 1), ("2 soatdan keyin", 2), ("4 soatdan keyin", 4), ("Ertaga", 24)):
        b.button(text=label, callback_data=ReminderCB(hours=hrs, lead_id=lead_id))
    b.adjust(2)
    return b.as_markup()


# ============ PM HISOBOT ZANJIRI ============
def report_type_kb() -> InlineKeyboardMarkup:
    """1-bosqich: hisobot turini tanlash."""
    b = InlineKeyboardBuilder()
    b.button(text="📊 Umumiy hisobot", callback_data=ReportTypeCB(rtype="general"))
    b.button(text="📞 Operator hisoboti", callback_data=ReportTypeCB(rtype="operator"))
    b.button(text="💻 Dasturchi hisoboti", callback_data=ReportTypeCB(rtype="developer"))
    b.adjust(1)
    return b.as_markup()


def report_employees_kb(rtype: str, employees: list[tuple[int, str]]) -> InlineKeyboardMarkup:
    """2-bosqich: xodimni tanlash (yoki barcha)."""
    b = InlineKeyboardBuilder()
    b.button(text="👥 Barchasi (umumiy)", callback_data=ReportEmpCB(rtype=rtype, emp_id=0))
    for emp_id, name in employees:
        b.button(text=name, callback_data=ReportEmpCB(rtype=rtype, emp_id=emp_id))
    b.adjust(1)
    return b.as_markup()


def report_period_kb(rtype: str, emp_id: int) -> InlineKeyboardMarkup:
    """3-bosqich: davrni tanlash."""
    b = InlineKeyboardBuilder()
    periods = [
        ("Bugun", "today"),
        ("Kecha", "yesterday"),
        ("Haftalik", "week"),
        ("Oylik", "month"),
        ("📅 Oraliq muddat", "custom"),
    ]
    for label, code in periods:
        b.button(text=label, callback_data=ReportPeriodCB(rtype=rtype, emp_id=emp_id, period=code))
    b.adjust(2)
    return b.as_markup()


# ============ PM: XODIMLAR VA LOYIHALAR (tugmali boshqaruv) ============
def staff_list_kb(users: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for u in users:
        b.button(text=f"{Role(u.role).label} · {u.full_name}", callback_data=StaffPickCB(user_id=u.id))
    b.adjust(1)
    return b.as_markup()


def role_pick_kb(user_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for r in Role:
        b.button(text=r.label, callback_data=RoleSetCB(user_id=user_id, role=r.value))
    b.button(text="⬅️ Orqaga", callback_data=PmNavCB(to="staff_list"))
    b.adjust(2)
    return b.as_markup()


def project_list_kb(projects: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in projects:
        b.button(text=f"📁 {p.name}", callback_data=ProjectPickCB(project_id=p.id))
    b.button(text="➕ Yangi loyiha", callback_data=NewProjectCB())
    b.adjust(1)
    return b.as_markup()


def project_detail_kb(project_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔗 Dasturchi biriktirish", callback_data=ProjectAssignCB(project_id=project_id))
    b.button(text="↔️ Boshqa dasturchi", callback_data=ProjectChangeDevCB(project_id=project_id))
    b.button(text="✏️ Nomi tahrirlash", callback_data=ProjectEditCB(project_id=project_id))
    b.button(text="🌐 URL tahrirlash", callback_data=ProjectEditUrlCB(project_id=project_id))
    b.button(text="🗑️ O'chirish", callback_data=ProjectDeleteCB(project_id=project_id))
    b.button(text="⬅️ Orqaga", callback_data=PmNavCB(to="project_list"))
    b.adjust(2)
    return b.as_markup()


def developer_pick_kb(project_id: int, developers: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for d in developers:
        b.button(text=f"👨‍💻 {d.full_name}", callback_data=DevPickCB(project_id=project_id, developer_id=d.id))
    b.button(text="⬅️ Orqaga", callback_data=ProjectPickCB(project_id=project_id))
    b.adjust(1)
    return b.as_markup()
