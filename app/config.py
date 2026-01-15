from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # PDF Generation Settings
    default_timeout: int = 30000  # milliseconds
    default_pdf_format: str = "A4"
    default_print_background: bool = True

    # Playwright Settings
    headless: bool = True


# Create a singleton settings instance
settings = Settings()
