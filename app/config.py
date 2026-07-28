import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # URL of OmniRoute Gateway (can be localhost or remote EC2 instance IP)
    OMNIROUTE_URL: str = os.getenv("OMNIROUTE_URL", "http://localhost:20128/v1")

    # Model to request from OmniRoute ('auto' uses intelligent key rotation & failover)
    DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "auto")

    # Concurrency limit for outgoing LLM requests to prevent overwhelming the gateway
    CONCURRENT_LLM_LIMIT: int = int(os.getenv("CONCURRENT_LLM_LIMIT", "50"))

    # Judge0 Code Execution API URL (Default to free public instance or local container)
    JUDGE0_URL: str = os.getenv("JUDGE0_URL", "https://ce.judge0.com")

    # Server host & port
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))


settings = Settings()
