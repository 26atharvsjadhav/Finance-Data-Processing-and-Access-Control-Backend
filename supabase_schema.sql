-- ============================================================
-- Finance Dashboard Backend — Supabase Schema
-- Run this in your Supabase SQL Editor to set up all tables.
-- ============================================================

-- Enable the uuid extension (already enabled on Supabase by default)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- -------------------------------------------------------
-- ENUM types
-- -------------------------------------------------------

CREATE TYPE user_role AS ENUM ('viewer', 'analyst', 'admin');
CREATE TYPE transaction_type AS ENUM ('income', 'expense');

-- -------------------------------------------------------
-- users table
-- We manage our own users (not Supabase Auth) so that we
-- have full control over roles and status.
-- -------------------------------------------------------

CREATE TABLE IF NOT EXISTS users (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email       TEXT UNIQUE NOT NULL,
    full_name   TEXT NOT NULL,
    hashed_password TEXT NOT NULL,
    role        user_role NOT NULL DEFAULT 'viewer',
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -------------------------------------------------------
-- financial_records table
-- -------------------------------------------------------

CREATE TABLE IF NOT EXISTS financial_records (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount      NUMERIC(15, 2) NOT NULL CHECK (amount > 0),
    type        transaction_type NOT NULL,
    category    TEXT NOT NULL,
    date        DATE NOT NULL,
    notes       TEXT,
    is_deleted  BOOLEAN NOT NULL DEFAULT FALSE,  -- soft delete
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -------------------------------------------------------
-- Indexes for common query patterns
-- -------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_records_user_id   ON financial_records(user_id);
CREATE INDEX IF NOT EXISTS idx_records_type       ON financial_records(type);
CREATE INDEX IF NOT EXISTS idx_records_category   ON financial_records(category);
CREATE INDEX IF NOT EXISTS idx_records_date       ON financial_records(date DESC);
CREATE INDEX IF NOT EXISTS idx_records_is_deleted ON financial_records(is_deleted);

-- -------------------------------------------------------
-- Trigger: auto-update updated_at on row change
-- -------------------------------------------------------

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER financial_records_updated_at
    BEFORE UPDATE ON financial_records
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- -------------------------------------------------------
-- Seed: default admin user
-- Password: Admin@123  (bcrypt hash — change in production)
-- -------------------------------------------------------

INSERT INTO users (email, full_name, hashed_password, role)
VALUES (
    'admin@finance.com',
    'System Admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewYpfQN5hpMQq8G2',
    'admin'
) ON CONFLICT (email) DO NOTHING;
