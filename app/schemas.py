from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    category: str = "auto"
    page: int = Field(default=1, ge=1, le=100)
    limit: int = Field(default=20, ge=1, le=50)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    chat_id: int | None = None
    language: str = Field(default="uz", pattern=r"^(uz|en|ru)$")
