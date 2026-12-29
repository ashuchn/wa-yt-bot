from typing import Optional
from app.db import get_conn
from app.config import settings

def enqueue_job(sender_wa_id: str, message_id: str, source_url: str) -> Optional[int]:
    sql = """
            insert into video_jobs (sender_wa_id, message_id, source_url, max_attempts)
            values (%s, %s, %s, %s)
            on conflict (message_id) do nothing
            returning id
        """
    
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (sender_wa_id, message_id, source_url, settings.job_max_attempts))
            row = cur.fetchone()
        conn.commit()
        return row['id'] if row else None

def claim_next_job() -> Optional[dict]:
    sql = """
            update video_jobs 
            set status = 'processing',
            attempts = attempts + 1,
            updated_at = now()
            where id = (
                select id from video_jobs 
                where status = 'pending' and attempts < max_attempts
                order by created_at
                limit 1
                for update skip locked
            )
            returning id, sender_wa_id, source_url, attempts, max_attempts;
        """
    
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            row = cur.fetchone()
        conn.commit()
        return row

def mark_completed(job_id: int) -> None:
    sql = "update video_jobs set status = 'completed', updated_at = now() where id = %s;"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (job_id,))
        conn.commit()

def mark_failed(job_id: int, error_message: str, retry: bool = False) -> None:
    new_status = "pending" if retry else "failed"
    sql = """
            update video_jobs
            set status = %s,
            error_message = %s,
            updated_at = now()
        where id = %s;
        """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (new_status, error_message[:1000], job_id))
        conn.commit()