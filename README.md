# Sayt Xizmati — CRM / Support / Analitika Telegram bot

aiogram 3.x + PostgreSQL/SQLite + Anthropic (Claude) AI yadrosi.
4 rol: **Mijoz · Dasturchi · Operator · PM**. Hisobotlar faqat PM uchun.

## Struktura
```
Sayt xizmati/
├── main.py                  # bot kirish nuqtasi (long-polling) + scheduler
├── config.py                # .env sozlamalari
├── requirements.txt
├── .env.example
├── database/
│   ├── schema.sql           # xom SQL (Users, Projects, Tasks, Leads)
│   ├── models.py            # SQLAlchemy 2.0 modellari
│   ├── enums.py             # rollar/statuslar + o'zbekcha nomlar
│   └── db.py                # engine, session, init_db (+PM bootstrap)
├── ai/
│   ├── prompt.py            # SYSTEM_PROMPT (siz bergan qoidalar)
│   └── core.py              # Claude bilan aloqa (ask_ai, classify_task)
├── keyboards/
│   ├── callbacks.py         # CallbackData fabrikalar
│   ├── inline.py            # hisobot zanjiri, task/lead tugmalari
│   └── reply.py             # rolga qarab asosiy menyu
├── middlewares/
│   ├── auth.py              # user+session biriktirish, avto-ro'yxat
│   └── role_filter.py       # RoleFilter — xavfsizlik qoidasi
├── states/states.py         # FSM holatlar
├── services/
│   ├── reports.py           # xom statistika (faqat raqamlar)
│   ├── periods.py           # bugun/kecha/hafta/oy/oraliq
│   ├── notify.py            # dev/PM/operatorga xabar
│   └── scheduler.py         # "Ko'tarmadi" eslatmalari
├── handlers/
│   ├── common.py            # /start + ruxsatsiz hisobot rad etish
│   ├── client.py            # murojaat -> AI turkum -> dev + PM nusxa
│   ├── developer.py         # vazifa holati [Jarayonda]/[Tugatildi]
│   ├── operator.py          # lid status + majburiy izoh + eslatma
│   └── pm.py                # HISOBOT ZANJIRI + loyiha/rol boshqaruvi
└── webhook/
    └── meta_ads.py          # FastAPI: Meta Ads lidlarini qabul qilish
```

## Xavfsizlik qoidasi qanday amalga oshirilgan
- Har bir rol routeri `router.message.filter(RoleFilter(Role.X))` bilan yopilgan.
- **Hisobotlar** `handlers/pm.py` da — butun router `RoleFilter(Role.PM)`. Boshqa rol
  hisobot so'zini yozsa, `common.py` dagi `deny_reports_for_non_pm` uni rad etadi.
- **Operator**: `LeadForm.waiting_comment` — izoh yozilmasa status saqlanmaydi.
  `Ko'tarmadi` → `waiting_reminder` → eslatma vaqti majburiy.

## Hisobot zanjiri (PM)
`📊 Hisobot olish` → **Turi** (Umumiy/Operator/Dasturchi) → **Xodim** (yoki Barchasi)
→ **Davr** (Bugun/Kecha/Haftalik/Oylik/Oraliq). Raqamlar `services/reports.py` da
hisoblanadi, matnli tahlilni Claude yozadi — hech narsa to'qib chiqarmaydi.

## Ishga tushirish
```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt
copy .env.example .env                               # va to'ldiring
python main.py                                       # bot
uvicorn webhook.meta_ads:app --host 0.0.0.0 --port 8000   # webhook (alohida)
```
> SQLite bilan test qilish uchun `.env` da `DATABASE_URL=sqlite+aiosqlite:///./sayt_xizmati.db`.
> Birinchi ishga tushirishda `.env` dagi `PM_TELEGRAM_IDS` avtomatik PM qilinadi.

## Meta Ads webhook test
```bash
curl -X POST http://localhost:8000/webhook/meta \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Ali Valiyev","phone":"+998901234567","campaign":"Instagram_Iyul"}'
```
Lid eng kam yuklangan operatorga biriktiriladi va unga darhol xabar boradi.
