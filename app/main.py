# Fastapi webhook server. It verifies webhook with meta, filters by your whitelist, extract youtube/instagram link, enqueue the job in postgresql and sends an immediate reply in the background

import re
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Query, BackgroundTasks, HTTPException
from fastapi.responses import PlainTextResponse
from app.config import settings
from app.db import init_db
from app.queue import enqueue_job
from app.whatsapp import send_text
import json
import logging
from logging.handlers import RotatingFileHandler
from fastapi import BackgroundTasks

# Configure dedicated logger for webhook payloads
webhook_logger = logging.getLogger("webhook")
webhook_logger.setLevel(logging.INFO)
webhook_logger.propagate = False # Avoid duplicate entries

# guard prevents duplicate handlers when auto-reload
if not webhook_logger.handlers:
    handler = RotatingFileHandler(
        "webhook_requests.log",
        maxBytes=5*1024*1024,
        backupCount=3,
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
    webhook_logger.addHandler(handler)

URL_REGEX = re.compile(
    r"(https?://(?:www\.|m\.)?(?:youtube\.com/(?:shorts/|watch\?v=)|youtu\.be/|instagram\.com/(?:reel|p)/)[^\s]+)",
    re.IGNORECASE,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="Whatsapp Video Bot", lifespan=lifespan)

@app.get("/health")
def health():
    return { "status" : "ok" }

@app.get('/webhook')
def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge")
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return PlainTextResponse(content=hub_challenge or "", status_code=200)
    raise HTTPException(status_code=403, detail="Verification failed")

@app.post("/webhook")
def receive_webhook(payload: dict, background_tasks: BackgroundTasks):

    # Log the full incoming payload as a single json line
    webhook_logger.info(json.dumps(payload, ensure_ascii=False))

    entries = payload.get("entry", [])
    for entry in entries:
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                if msg.get("type") != "text" :
                    continue

                sender = msg.get("from", "")
                if sender not in settings.allowed_number_set:
                    continue

                text_body = msg.get("text", {}).get("body", "")
                match = URL_REGEX.search(text_body)
                if not match: 
                    continue

                url = match.group(1)
                message_id = msg.get("id", "")
                job_id = enqueue_job(sender, message_id, url)



                if job_id:
                    background_tasks.add_task(
                        send_text, sender, "Got it!! Processing your video..."
                    )
    return  { "status" : "received" }

