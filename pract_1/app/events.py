from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Article(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    source: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    link: HttpUrl
    html: str = Field(default="", max_length=50000)
