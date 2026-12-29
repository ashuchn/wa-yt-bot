from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    port: int = 3000
    log_level: str = "INFO"

    database_url: str

    whatsapp_api_version: str = "v27.0"
    whatsapp_phone_number_id: str
    whatsapp_access_token: str
    whatsapp_verify_token: str

    allowed_numbers: str = ""
    
    max_video_mb: float = 15.5
    max_duration_seconds: int = 300
    tmp_media_dir: str = "/tmp/jobs"
    ydlp_cookies_path: str = "/app/cookies/cookies.txt"
    worker_poll_interval: float = 2.0
    job_max_attempts: int = 2

    @property
    def allowed_number_set(self) -> set[str]:
        return {
            num.strip()
            for num in self.allowed_numbers.split(",")
            if num.strip()
        }
    
settings = Settings()