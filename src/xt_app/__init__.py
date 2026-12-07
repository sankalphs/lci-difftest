from xt_core import slug, words


def title_slug(title: str) -> str:
    return slug(title)[:20]


def summary(text: str) -> str:
    return f"{words(text)} words"
