import os
import subprocess
from pathlib import Path
from typing import Tuple
import yt_dlp
from app.config import settings

def __run_ffmpeg(input_path: str, output_path: str, max_height: int, crf: int) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", f"scale='min({max_height}, iw)':-2",
        "-c:v", "libx264",
        "-profile:v", "main",
        "-bf","0",
        "-preset", "fast",
        "-crf", str(crf),
        "-c:a", "aac",
        "-b:a", "96k",
        "-ac" , "2",
        "-movflags", "+faststart",
        output_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def download_and_encode(job_id: int, url: str) -> Tuple[str, str, list[str]]:
    """
    Download and encodes a video for whatsapp
    returns: (final_file_path, media_kind, ['video'|'document'], all_temp_files)
    """
    os.makedirs(settings.tmp_media_dir, exist_ok=True)
    raw_template = os.path.join(settings.tmp_media_dir, f"{job_id}_raw.%(ext)s")
    raw_mp4 = os.path.join(settings.tmp_media_dir, f"{job_id}_raw.mp4")
    final_mp4 = os.path.join(settings.tmp_media_dir, f"{job_id}_final.mp4")
    temp_files = [raw_mp4, final_mp4]

    ydl_opts = {
        "format" : "bv*[height<=720]+ba/b[height<=720]/b",
        "merge_output" : "mp4",
        "outtmpl" : raw_template,
        "quiet" : True,
        "no_warnings" : True,
        "noplaylist" : True,
    }

    if os.path.isfile(settings.ydlp_cookies_path):
        ydl_opts["cookiefile"] = settings.ydlp_cookies_path
    
    # Check duration before downloading

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download = False)
        duration = info.get("duration") or 0
        if duration > settings.max_duration_seconds:
            raise ValueError(f"Video is too long ({duration}s). Max allowed is {settings.max_duration_seconds}s")
        
        ydl.download([url])
    
    # handle case where yt-dlp saved with a different extension
    if not os.path.exists(raw_mp4):
        matches = list(Path(settings.tmp_media_dir).glob(f"{job_id}_raw.*"))
        if not matches:
            raise FileNotFoundError("Downloaded media not found")
        raw_mp4 = str(matches[0])
        temp_files.append(raw_mp4)
    
    # Transcode to 720p whatsapp safe H.264/AAC
    __run_ffmpeg(raw_mp4, final_mp4, max_height=720, crf=26)
    size_mb = os.path.getsize(final_mp4)/ (1024 * 1024)

    # Re-compress to 480p if still over limit
    if size_mb > settings.max_video_mb:
        __run_ffmpeg(raw_mp4, final_mp4, max_height=480, crf=30)
        size_mb = os.path.getsize(final_mp4) / (1024 * 1024)
    
    if size_mb <= settings.max_video_mb:
        return final_mp4, "video", temp_files
    elif size_mb <= 100.0:
        return final_mp4, "document", temp_files
    else:
        raise ValueError(f"Compressed video is still too large ({size_mb:.1f} MB).")

def cleanup_files(paths: list[str]) -> None:
    for path in set(paths):
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError:
            pass