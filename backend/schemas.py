from pydantic import BaseModel, Field, HttpUrl


class CrawlRequest(BaseModel):
    profile_url: HttpUrl
    limit: int = Field(default=10, ge=1, le=10)
    headless: bool = True
    use_cookies: bool = True
    storage_state_file: str | None = None
