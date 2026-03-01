from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    # LLM Settings (ModelScope)
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api-inference.modelscope.cn/v1"
    LLM_MODEL_ID: str = "ZhipuAI/GLM-5"

    # External API Settings
    WORD_API_TOKEN: str = ""
    WORD_CONVERT_API_URL: str = "http://api.gyzg.com.cn:5000/api/convert"

    # CORS Settings
    CORS_ORIGINS: str = "http://localhost:3000,http://192.168.80.187:3000"
    
    # Debug Mode
    DEBUG: bool = False

    # App Limits
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_EXCEL_COLUMNS: int = 30
    MAX_SHEETS: int = 20
    MAX_PROCESS_TIME: int = 1200

    # Analysis Settings
    DEFAULT_RATIO_G: int = 60
    DEFAULT_RATIO_E: int = 15
    MIN_RATIO_G: int = 50
    MAX_RATIO_G: int = 80
    MIN_RATIO_E: int = 10
    MAX_RATIO_E: int = 30

    # Paths
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    REPORT_DIR: str = os.path.join(BASE_DIR, "reports")
    ASSETS_DIR: str = os.path.join(BASE_DIR, "assets")
    TEMPLATE_PATH: str = os.path.join(ASSETS_DIR, "standard_score_template.xlsx")
    CHINESE_FONT_PATH: str = os.path.join(BASE_DIR, "方正仿宋_GB2312.ttf")

    @property
    def cors_origins_list(self) -> list:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()

# Ensure directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.REPORT_DIR, exist_ok=True)
os.makedirs(settings.ASSETS_DIR, exist_ok=True)
