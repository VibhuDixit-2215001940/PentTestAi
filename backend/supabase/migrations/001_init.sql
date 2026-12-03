-- PentestAI initial schema (Supabase Postgres)
create extension if not exists "pgcrypto";

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  email text not null unique,
  hashed_password text not null,
  is_active boolean not null default true
);

create table if not exists scans (
  id uuid primary key default gen_random_uuid(),
  scan_name text not null,
  description text not null default '',
  target text not null default '',
  type text not null,
  user_id uuid not null references users(id) on delete cascade,
  is_deleted boolean not null default false,
  deleted_at timestamp without time zone,
  created_at timestamp without time zone not null default (now() at time zone 'utc')
);
create index if not exists idx_scans_user_id on scans(user_id);
create index if not exists idx_scans_is_deleted on scans(is_deleted);

create table if not exists agents (
  id uuid primary key default gen_random_uuid(),
  uuid_str text not null,
  hostname text not null,
  os text not null,
  access_key text not null,
  user_id uuid not null references users(id) on delete cascade,
  status text not null default 'offline',
  last_seen timestamp without time zone not null default (now() at time zone 'utc'),
  version text not null default '1.1.0',
  created_at timestamp without time zone not null default (now() at time zone 'utc')
);
create unique index if not exists idx_agents_access_key on agents(access_key);
create index if not exists idx_agents_hostname on agents(hostname);
create index if not exists idx_agents_user_id on agents(user_id);

create table if not exists scan_tasks (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references agents(id) on delete cascade,
  scan_id uuid not null references scans(id) on delete cascade,
  target text not null default '',
  scan_type text not null,
  profile text not null default 'fast',
  status text not null default 'pending',
  created_at timestamp without time zone not null default (now() at time zone 'utc'),
  completed_at timestamp without time zone
);
create index if not exists idx_scan_tasks_agent_status on scan_tasks(agent_id, status);
create index if not exists idx_scan_tasks_created_at on scan_tasks(created_at);

create table if not exists scan_results (
  id uuid primary key default gen_random_uuid(),
  scan_id uuid not null references scans(id) on delete cascade,
  reference_id text not null,
  created_at timestamp without time zone not null default (now() at time zone 'utc'),
  source text not null default 'web',
  is_completed boolean not null default false,
  is_failed boolean not null default false,
  has_error boolean not null default false,
  error_message text,
  start_time timestamp without time zone,
  end_time timestamp without time zone,
  elapsed double precision,
  report_html text,
  vulnerabilities jsonb
);
create index if not exists idx_scan_results_reference_id on scan_results(reference_id);
create index if not exists idx_scan_results_scan_id on scan_results(scan_id);
create index if not exists idx_scan_results_created_at on scan_results(created_at);

create table if not exists notifications (
  id uuid primary key default gen_random_uuid(),
  date timestamp without time zone,
  acknowledged boolean not null default false,
  user_id uuid not null references users(id) on delete cascade,
  message text not null
);
create index if not exists idx_notifications_user_id on notifications(user_id);

create table if not exists agent_logs (
  id uuid primary key default gen_random_uuid(),
  agent_id uuid not null references agents(id) on delete cascade,
  log_message text not null,
  level text not null default 'INFO',
  created_at timestamp without time zone not null default (now() at time zone 'utc')
);
create index if not exists idx_agent_logs_agent_id on agent_logs(agent_id);

create table if not exists activation_passes (
  id uuid primary key default gen_random_uuid(),
  code text not null,
  user_id uuid not null references users(id) on delete cascade,
  ip_address text,
  expires_at timestamp without time zone not null,
  is_used boolean not null default false
);
create index if not exists idx_activation_passes_code on activation_passes(code);

create table if not exists smtp_configs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users(id) on delete cascade,
  host text not null,
  port integer not null check (port > 0),
  sender text not null,
  encryption text not null,
  auth_method text not null,
  username text,
  password text
);
create index if not exists idx_smtp_configs_user_id on smtp_configs(user_id);

create table if not exists type_scans (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  description text not null,
  type text not null,
  image text not null,
  coming_soon boolean not null default false,
  premium_feat boolean not null default false
);
create unique index if not exists idx_type_scans_name on type_scans(name);
