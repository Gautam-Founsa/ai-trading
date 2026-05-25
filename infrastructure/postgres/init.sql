-- AI Trading Platform — PostgreSQL Initialization
-- Creates database extensions and base configuration

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable full-text search optimization
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Enable encrypted storage
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Performance settings
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET work_mem = '16MB';
ALTER SYSTEM SET maintenance_work_mem = '256MB';
ALTER SYSTEM SET effective_cache_size = '2GB';
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET checkpoint_completion_target = 0.9;

-- Create read-only role for analytics
CREATE ROLE aitrade_readonly;
GRANT CONNECT ON DATABASE aitrade_db TO aitrade_readonly;
GRANT USAGE ON SCHEMA public TO aitrade_readonly;

-- Row-level security will be enabled per-table by Alembic migrations
