"""FSM holatlar (State) — ko'p bosqichli dialoglar uchun."""
from aiogram.fsm.state import State, StatesGroup


class ClientForm(StatesGroup):
    """Mijoz avval loyiha kodini kiritadi, keyin murojaat yozadi."""
    waiting_access_code = State()  # loyihaga bog'lanish uchun maxsus kod
    waiting_message = State()


class LeadForm(StatesGroup):
    """Operator lid statusini o'zgartiradi."""
    waiting_comment = State()      # majburiy izoh
    waiting_reminder = State()     # "Ko'tarmadi" -> eslatma vaqti


class ReportForm(StatesGroup):
    """PM hisobot zanjiri: Turi -> Xodim -> Davr -> (Oraliq sanalar)."""
    waiting_custom_range = State()


class PmForm(StatesGroup):
    """PM yangi loyiha yaratadi yoki tahrirlaydi."""
    waiting_project_name = State()
    waiting_project_url = State()
    waiting_edit_name = State()
    waiting_edit_url = State()
