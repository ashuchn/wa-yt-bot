# Handles all outbound calls to meta's whatsapp cloud api using httpx

import os
import httpx
from app.config import settings

BASE_URL=BASE_URL = f"https://graph.facebook.com/{settings.whatsapp_api_version}/{settings.whatsapp_phone_number_id}"
AUTH_HEADERS = {"Authorization": f"Bearer {settings.whatsapp_access_token}"}

def send_text(to: str, body: str) -> None:
    payload = {
        "messaging_product" : "whatsapp",
        "to" : to,
        "type" : "text",
        "text" : {
            "body" : body
        }
    }

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(f"{BASE_URL}/messages", headers=AUTH_HEADERS, json=payload)
        resp.raise_for_status()

def upload_media(file_path: str, mime_type: str = "video/mp4") -> str:
    filename = os.path.basename(file_path)
    with open(file_path , "rb") as f: # opens a file in Read Binary mode which is required for streaming video bytes in multipart upload
        files = { "file" : (filename, f, mime_type) }
        data = { "messaging_product" : "whatsapp", "type" : mime_type }
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{BASE_URL}/media", headers=AUTH_HEADERS, data=data, files=files)
            resp.raise_for_status() # throws an exception if meta returns a 4xx or 5xx http status
            return resp.json()["id"]
        
def send_media(to: str, media_id: str, kind: str = "video", caption: str = "") -> None:
    media_obj = { "id" : media_id }
    if caption:
        media_obj["caption"] = caption
    if kind == "document":
        media_obj["filename"] = "video.mp4"
    
    payload = {
        "messaging_product" : "whatsapp",
        "to" : to,
        "type" : kind,
        kind: media_obj
    }

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(f"{BASE_URL}/messages", headers=AUTH_HEADERS, json=payload)
        resp.raise_for_status()
    