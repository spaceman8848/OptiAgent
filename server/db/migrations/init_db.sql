-- OptiAgent Database Initialization Script
-- PostgreSQL 15+

-- Enable pgcrypto for UUID generation
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ─── Test Sessions ──────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS test_sessions (
    session_id      VARCHAR(36) PRIMARY KEY,
    user_id         VARCHAR(100) NOT NULL,
    station_id      VARCHAR(100),
    module_id       VARCHAR(200),
    module_type     VARCHAR(100),
    start_time      TIMESTAMP NOT NULL DEFAULT NOW(),
    end_time        TIMESTAMP,
    status          VARCHAR(20) NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'completed', 'failed', 'interrupted', 'paused')),
    operator        VARCHAR(100) NOT NULL DEFAULT '',
    context_data    JSONB DEFAULT '{}',
    conversation_history JSONB DEFAULT '[]',
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_test_sessions_user_status ON test_sessions(user_id, status);
CREATE INDEX IF NOT EXISTS ix_test_sessions_station ON test_sessions(station_id);
CREATE INDEX IF NOT EXISTS ix_test_sessions_start_time ON test_sessions(start_time DESC);
CREATE INDEX IF NOT EXISTS ix_test_sessions_module_type ON test_sessions(module_type);

-- ─── Test Results ───────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS test_results (
    result_id       SERIAL PRIMARY KEY,
    session_id      VARCHAR(36) NOT NULL REFERENCES test_sessions(session_id) ON DELETE CASCADE,
    skill_name      VARCHAR(100) NOT NULL,
    measurement_name VARCHAR(200) NOT NULL,
    value           DOUBLE PRECISION,
    unit            VARCHAR(20) NOT NULL DEFAULT '',
    spec_min        DOUBLE PRECISION,
    spec_max        DOUBLE PRECISION,
    passed          BOOLEAN,
    status          VARCHAR(20) NOT NULL DEFAULT 'PASS'
                    CHECK (status IN ('PASS', 'FAIL', 'ERROR', 'SKIP', 'RUNNING')),
    message         TEXT NOT NULL DEFAULT '',
    timestamp       TIMESTAMP NOT NULL DEFAULT NOW(),
    extra_data      JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS ix_test_results_session_id ON test_results(session_id);
CREATE INDEX IF NOT EXISTS ix_test_results_skill_name ON test_results(skill_name);
CREATE INDEX IF NOT EXISTS ix_test_results_timestamp ON test_results(timestamp DESC);
CREATE INDEX IF NOT EXISTS ix_test_results_passed ON test_results(passed);
CREATE INDEX IF NOT EXISTS ix_test_results_status ON test_results(status);

-- ─── Checkpoints ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS checkpoints (
    id                   SERIAL PRIMARY KEY,
    session_id           VARCHAR(36) NOT NULL REFERENCES test_sessions(session_id) ON DELETE CASCADE,
    suite_name           VARCHAR(200) NOT NULL,
    last_step            VARCHAR(500) NOT NULL,
    completed_conditions JSONB DEFAULT '{}',
    saved_state          JSONB DEFAULT '{}',
    created_at           TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_checkpoints_session_id ON checkpoints(session_id);
CREATE UNIQUE INDEX IF NOT EXISTS uix_checkpoints_session_suite ON checkpoints(session_id, suite_name);

-- ─── Module Specs ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS module_specs (
    id           SERIAL PRIMARY KEY,
    module_type  VARCHAR(100) NOT NULL,
    test_item    VARCHAR(100) NOT NULL,
    spec_min     DOUBLE PRECISION,
    spec_max     DOUBLE PRECISION,
    unit         VARCHAR(20) NOT NULL DEFAULT '',
    standard_ref VARCHAR(200),
    condition    VARCHAR(200)
);

CREATE INDEX IF NOT EXISTS ix_module_specs_module_type ON module_specs(module_type);
CREATE UNIQUE INDEX IF NOT EXISTS uix_module_specs_type_item ON module_specs(module_type, test_item);

-- ─── Terminology ─────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS terminology (
    id             SERIAL PRIMARY KEY,
    term           VARCHAR(100) NOT NULL UNIQUE,
    aliases        JSONB DEFAULT '[]',
    full_name      VARCHAR(500) NOT NULL DEFAULT '',
    description    TEXT NOT NULL DEFAULT '',
    related_skills JSONB DEFAULT '[]'
);

CREATE INDEX IF NOT EXISTS ix_terminology_term ON terminology(term);

-- ─── Station Registry ─────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS station_registry (
    station_id      VARCHAR(100) PRIMARY KEY,
    hostname        VARCHAR(200) NOT NULL,
    ip              VARCHAR(50) NOT NULL DEFAULT '',
    location        VARCHAR(200) NOT NULL DEFAULT '',
    capabilities    JSONB DEFAULT '[]',
    instruments     JSONB DEFAULT '[]',
    status          VARCHAR(20) NOT NULL DEFAULT 'online'
                    CHECK (status IN ('online', 'offline', 'busy', 'error')),
    last_heartbeat  TIMESTAMP,
    current_user    VARCHAR(100),
    port            INTEGER NOT NULL DEFAULT 8001,
    registered_at   TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_station_registry_status ON station_registry(status);

-- ─── Seed Data: Sample Module Specs ──────────────────────────────────────────

INSERT INTO module_specs (module_type, test_item, spec_min, spec_max, unit, standard_ref, condition)
VALUES
    ('SFP28-100G-SR', 'tx_power',           -8.0,   3.0,  'dBm', 'IEEE 802.3cm', '25°C'),
    ('SFP28-100G-SR', 'rx_power',          -10.3,   3.0,  'dBm', 'IEEE 802.3cm', '25°C'),
    ('SFP28-100G-SR', 'extinction_ratio',    3.0,  NULL,  'dB',  'IEEE 802.3cm', '25°C'),
    ('SFP28-100G-SR', 'tdecq',             NULL,    4.5,  'dB',  'IEEE 802.3cm', '25°C'),
    ('SFP28-100G-SR', 'sensitivity',       NULL,  -10.3,  'dBm', 'IEEE 802.3cm', 'BER=5e-5'),
    ('SFP28-100G-SR', 'voltage_3v3',        3.135,  3.465,'V',   'SFF-8402',     'nominal'),
    ('SFP28-100G-SR', 'tx_bias_current',    2.0,   15.0,  'mA',  'SFF-8402',     '25°C'),
    ('SFP28-100G-SR', 'power_consumption', NULL,    1.5,  'W',   'SFF-8402',     'max')
ON CONFLICT (module_type, test_item) DO NOTHING;

-- ─── Update Trigger ───────────────────────────────────────────────────────────

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trig_test_sessions_updated
    BEFORE UPDATE ON test_sessions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE OR REPLACE TRIGGER trig_station_registry_updated
    BEFORE UPDATE ON station_registry
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
