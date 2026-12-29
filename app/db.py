import psycopg
from psycopg.rows import dict_row
from app.config import settings

SCHEMA_SQL = """
    create table if not exists video_jobs(
        id bigserial primary key,
        sender_wa_id varchar(32) not null,
        message_id varchar(128) unique,
        source_url TEXT not null,
        status varchar(20) not null default 'pending',
        attempts int not null default 0,
        max_attempts int not null default 2,
        error_message text,
        created_at timestamptz not null default now(),
        updated_at timestamptz not null default now()
    );

    create index if not exists idx_video_jobs_status_created
        on video_jobs(status, created_at)
        where status = 'pending';
"""

def get_conn() -> psycopg.Connection:
    return psycopg.connect(settings.database_url, row_factory=dict_row)

def init_db() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
        conn.commit()