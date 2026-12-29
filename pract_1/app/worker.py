from . import jobs, storage
from .feeds import read_feed


def process(feed):
    saved = 0
    articles = read_feed(feed)
    for article in articles:
        # TODO 2: добавьте в журнал источник и результат сохранения.
        print(article.title)
        saved += storage.save(article)
    print(f"saved={saved} duplicate={len(articles) - saved}")
    return len(articles)


if __name__ == "__main__":
    storage.init()
    jobs.consume(process)
