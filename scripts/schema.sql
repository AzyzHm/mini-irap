-- Run once in the Supabase SQL editor.
create table users (
  id uuid primary key default gen_random_uuid(),
  email text not null unique,
  full_name text not null,
  password_hash text not null,
  role text not null default 'user' check (role in ('user', 'admin')),
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create table refresh_tokens (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  token_hash text not null unique,
  expires_at timestamptz not null,
  revoked_at timestamptz,
  created_at timestamptz not null default now()
);

create table login_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  ip text,
  user_agent text,
  success boolean not null,
  created_at timestamptz not null default now()
);

create table imports (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references users (id) on delete cascade,
  filename text not null,
  storage_path text not null,
  segments jsonb not null,
  works jsonb not null,
  config jsonb not null,
  created_at timestamptz not null default now()
);

create table reports (
  id uuid primary key default gen_random_uuid(),
  import_id uuid not null references imports (id) on delete cascade,
  model text not null,
  content jsonb not null,
  facts jsonb not null,
  saved boolean not null default false,
  created_at timestamptz not null default now()
);

create index on refresh_tokens (user_id);
create index on login_events (user_id, created_at desc);
create index on imports (user_id, created_at desc);
create index on reports (import_id);

-- RLS with no policy: only the backend (secret key) can read or write.
alter table users enable row level security;
alter table refresh_tokens enable row level security;
alter table login_events enable row level security;
alter table imports enable row level security;
alter table reports enable row level security;

-- New tables are not exposed to the Data API without an explicit grant.
grant usage on schema public to service_role;
grant select, insert, update, delete
  on users, refresh_tokens, login_events, imports, reports to service_role;

insert into storage.buckets (id, name, public)
values ('csv', 'csv', false)
on conflict (id) do nothing;