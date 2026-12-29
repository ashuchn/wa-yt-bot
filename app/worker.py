# Standalone background worker that polls postgresql, downloads and encodes the video, sends it back on whatsapp and always cleans up temp files

import logging
import time
import yt_dlp
from app.config import settings
from app.db import init_db
from app.queue import claim_next_job, mark_completed, mark_failed
from app.media import download_and_encode, cleanup_files
from app.whatsapp import upload_media, send_media, send_text

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("worker")


def process_job(job: dict) -> None:
    job_id = job["id"]
    sender = job["sender_wa_id"]
    url = job["source_url"]
    temp_files: list[str] = []

    logger.info(f"Claimed job ${job_id} for sender {sender}: {url}")
    try:
        final_path, media_kind, temp_files = download_and_encode(job_id, url)
        media_id = upload_media(final_path, mime_type="video/mp4")
        send_media(sender, media_id, kind=media_kind, caption="Here is your video!")
        mark_completed(job_id)
        logger.info(f"Completed job #{job_id} ({media_kind})")
    except (yt_dlp.utils.DownloadError, ValueError) as exc:
        logger.warning(f"Permanent error on job ${job_id}: {exc}")
        mark_failed(job_id, str(exc), retry=False)
        
        try:
            send_text(sender, f"Sorry, i couldn't process that link: {str(exc)[:180]}")
        except Exception:
            pass
    except Exception as exc:
        should_retry = job["attempts"] < job["max_attempts"]
        logger.exception(f"Unexpected error on job #{job_id} (retry={should_retry}): {exc}")
        mark_failed(job_id, str(exc), retry=should_retry)
        if not should_retry:
            try: 
                send_text(sender, "Sorry, something went wrong while processing your video. Please try again later.")
            except Exception:
                pass
    finally:
        cleanup_files(temp_files)

def run_worker() -> None:
    logger.info("Initializing DB and starting worker...")
    init_db()
    while True:
        try:
            job = claim_next_job()
            if job:
                process_job(job)
            else:
                time.sleep(settings.worker_poll_interval)
        except Exception as exc:
            logger.exception(f"Worker loop error: {exc}")
            time.sleep(5)

if __name__ == "__main__":
    run_worker()