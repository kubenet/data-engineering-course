from pydantic import BaseModel, ConfigDict, Field, HttpUrl

BROKER = "kafka:9092"
TOPIC = "rss.articles.v1"
GROUP = "rss-writers"


class Article(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    source: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    link: HttpUrl
    html: str = Field(default="", max_length=50000)
