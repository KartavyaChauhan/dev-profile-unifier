"""Centralized application configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	github_token: str = ""
	github_api_base_url: str = "https://api.github.com"
	github_api_timeout_seconds: float = 10.0
	github_api_max_retries: int = 3
	github_api_backoff_seconds: float = 0.5
	github_repo_page_limit: int = 10
	github_org_page_limit: int = 5
	stackoverflow_api_key: str = ""
	stackoverflow_base_url: str = "https://api.stackexchange.com/2.3"
	stackoverflow_site: str = "stackoverflow"
	stackoverflow_api_timeout_seconds: float = 10.0
	stackoverflow_api_max_retries: int = 3
	stackoverflow_api_backoff_seconds: float = 0.5
	stackoverflow_activity_page_size: int = 20
	devto_base_url: str = "https://dev.to/api"
	devto_api_timeout_seconds: float = 10.0
	devto_api_max_retries: int = 3
	devto_api_backoff_seconds: float = 0.5
	devto_articles_page_size: int = 30
	hackernews_base_url: str = "https://hn.algolia.com/api/v1"
	hackernews_api_timeout_seconds: float = 10.0
	hackernews_api_max_retries: int = 3
	hackernews_api_backoff_seconds: float = 0.5
	hackernews_activity_page_size: int = 30
	gemini_api_key: str = ""
	supabase_url: str = ""
	supabase_key: str = ""
	database_url: str = ""

	model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
