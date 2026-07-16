"""CallbackData fabrikalar — inline tugmalar ma'lumotini xavfsiz uzatish."""
from aiogram.filters.callback_data import CallbackData


class TaskCB(CallbackData, prefix="task"):
    action: str      # start | done
    task_id: int


class LeadCB(CallbackData, prefix="lead"):
    action: str      # set_status
    lead_id: int
    status: str      # interested | thinking | no_answer | rejected


# --- PM hisobot zanjiri: Turi -> Xodim -> Davr ---
class ReportTypeCB(CallbackData, prefix="rpt_type"):
    rtype: str       # general | operator | developer


class ReportEmpCB(CallbackData, prefix="rpt_emp"):
    rtype: str
    emp_id: int      # 0 = umumiy (barcha xodimlar)


class ReportPeriodCB(CallbackData, prefix="rpt_per"):
    rtype: str
    emp_id: int
    period: str      # today | yesterday | week | month | custom


class ReminderCB(CallbackData, prefix="rem"):
    hours: int       # 1 | 2 | 4 | 24
    lead_id: int


# --- PM: xodimlar va loyihalar boshqaruvi (tugmalar orqali, matn yozmasdan) ---
class StaffPickCB(CallbackData, prefix="staff"):
    user_id: int


class RoleSetCB(CallbackData, prefix="roleset"):
    user_id: int
    role: str        # client | developer | operator | pm


class ProjectPickCB(CallbackData, prefix="proj"):
    project_id: int


class ProjectAssignCB(CallbackData, prefix="passign"):
    project_id: int


class DevPickCB(CallbackData, prefix="devpick"):
    project_id: int
    developer_id: int


class NewProjectCB(CallbackData, prefix="newproj"):
    pass


class PmNavCB(CallbackData, prefix="pmnav"):
    to: str          # staff_list | project_list


class ProjectEditCB(CallbackData, prefix="proj_edit"):
    project_id: int
    field: str = "name"  # name | url


class ProjectEditUrlCB(CallbackData, prefix="proj_edit_url"):
    project_id: int


class ProjectDeleteCB(CallbackData, prefix="proj_del"):
    project_id: int


class ProjectConfirmDelCB(CallbackData, prefix="proj_del_ok"):
    project_id: int


class ProjectChangeDevCB(CallbackData, prefix="proj_chdev"):
    project_id: int
