"""Centralized application configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	github_token: str = ""
	gemini_api_key: str = ""
	supabase_url: str = ""
	supabase_key: str = ""
	database_url: str = ""

	model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
