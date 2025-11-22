import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-change-me")
    DATABASE_URL = os.getenv("DATABASE_URL")
    JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-change-me")
    JWT_EXP_MINUTES = int(os.getenv("JWT_EXP_MINUTES", "60"))
    TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")
    DEFAULT_HR_CONTACT = os.getenv("DEFAULT_HR_CONTACT", "+91XXXXXXXXXX")
    DEFAULT_OFFICE_ADDRESS = os.getenv("DEFAULT_OFFICE_ADDRESS", "Marine Lines, Mumbai")
    TELEPHONY_WEBHOOK_SECRET = os.getenv("TELEPHONY_WEBHOOK_SECRET", "change-me")
    SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
    SMS_SENDER_ID = os.getenv("SMS_SENDER_ID", "SKLBRT")
    
    # Bolna AI Configuration
    BOLNA_API_KEY = os.getenv("BOLNA_API_KEY", "bn-5855c6a4b2aa4f3a849770603453d4b0")
    BOLNA_AGENT_ID = os.getenv("BOLNA_AGENT_ID", "237cb490-6d58-4290-991e-54c1db75278e")
    BOLNA_BASE_URL = os.getenv("BOLNA_BASE_URL", "https://api.bolna.ai")
    
    # AI Sensy WhatsApp Configuration
    AI_SENSY_API_KEY = os.getenv("AI_SENSY_API_KEY", "")
    AI_SENSY_BASE_URL = os.getenv("AI_SENSY_BASE_URL", "https://backend.aisensy.com/campaign/t1/api/v2")
    AI_SENSY_TEMPLATE_ID = os.getenv("AI_SENSY_TEMPLATE_ID", "selection_confirmation")

    # Development/testing flags
    # Set USE_FAKE_PHONE=false in production or when using real provider
    USE_FAKE_PHONE = os.getenv("USE_FAKE_PHONE", "true").lower() in ("1","true","yes")
