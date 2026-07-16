-- ============================================================================
--  SAYT XIZMATI — Ma'lumotlar bazasi strukturasi (PostgreSQL)
--  Rollar: client (Mijoz), developer (Dasturchi), operator (Operator), pm (PM)
-- ============================================================================

-- 1) FOYDALANUVCHILAR ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id           BIGSERIAL PRIMARY KEY,
    telegram_id  BIGINT UNIQUE NOT NULL,
    full_name    VARCHAR(255) NOT NULL,
    username     VARCHAR(255),
    phone        VARCHAR(32),
    role         VARCHAR(20)  NOT NULL DEFAULT 'client'
                 CHECK (role IN ('client', 'developer', 'operator', 'pm')),
    is_active    BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2) LOYIHALAR (Saytlar) — PM tomonidan dasturchiga biriktiriladi -------------
CREATE TABLE IF NOT EXISTS projects (
    id             BIGSERIAL PRIMARY KEY,
    name           VARCHAR(255) NOT NULL,          -- "Gilam yuvish sexi sayti"
    access_code    VARCHAR(12)  NOT NULL UNIQUE,   -- mijoz botga kiritadigan maxsus kod
    url            VARCHAR(512),                   -- saytning URL'i (ixtiyoriy)
    client_id      BIGINT REFERENCES users(id) ON DELETE SET NULL,   -- Mijoz
    developer_id   BIGINT REFERENCES users(id) ON DELETE SET NULL,   -- Mas'ul dasturchi
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 3) VAZIFALAR (Tasklar) — Mijoz murojaati -> Dasturchi -----------------------
CREATE TABLE IF NOT EXISTS tasks (
    id            BIGSERIAL PRIMARY KEY,
    project_id    BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    client_id     BIGINT REFERENCES users(id) ON DELETE SET NULL,
    developer_id  BIGINT REFERENCES users(id) ON DELETE SET NULL,
    title         VARCHAR(500) NOT NULL,
    description   TEXT,
    -- AI turkumlashtiradi: bug / design / text / feature
    category      VARCHAR(20)  NOT NULL DEFAULT 'bug'
                  CHECK (category IN ('bug', 'design', 'text', 'feature')),
    -- Holat: new -> in_progress -> done
    status        VARCHAR(20)  NOT NULL DEFAULT 'new'
                  CHECK (status IN ('new', 'in_progress', 'done')),
    sla_hours     INTEGER      NOT NULL DEFAULT 24,    -- muddat (SLA)
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(), -- ochilgan vaqt
    started_at    TIMESTAMPTZ,                         -- [Jarayonda] boshlangan
    closed_at     TIMESTAMPTZ                          -- [Tugatildi] yopilgan
);

-- 4) LIDLAR (Meta Ads) — Operatorga biriktiriladi -----------------------------
CREATE TABLE IF NOT EXISTS leads (
    id             BIGSERIAL PRIMARY KEY,
    full_name      VARCHAR(255) NOT NULL,
    phone          VARCHAR(32),
    campaign       VARCHAR(255),                  -- Kampaniya nomi
    source         VARCHAR(64)  DEFAULT 'meta_ads',
    operator_id    BIGINT REFERENCES users(id) ON DELETE SET NULL,
    -- Statuslar: new / interested / thinking / no_answer / rejected
    status         VARCHAR(20)  NOT NULL DEFAULT 'new'
                   CHECK (status IN ('new', 'interested', 'thinking', 'no_answer', 'rejected')),
    comment        TEXT,                          -- majburiy izoh
    reminder_at    TIMESTAMPTZ,                   -- "Ko'tarmadi" eslatma vaqti
    reminded       BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Indekslar (hisobotlar tez ishlashi uchun) -----------------------------------
CREATE INDEX IF NOT EXISTS idx_tasks_developer  ON tasks(developer_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status     ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_created    ON tasks(created_at);
CREATE INDEX IF NOT EXISTS idx_leads_operator   ON leads(operator_id);
CREATE INDEX IF NOT EXISTS idx_leads_status     ON leads(status);
CREATE INDEX IF NOT EXISTS idx_leads_reminder   ON leads(reminder_at) WHERE reminded = FALSE;
