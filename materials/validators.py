import re
from urllib.parse import urlsplit

from rest_framework import serializers


YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com"}
LINK_PATTERN = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|www\.)[^\s<>\"']+"
    r"|(?<![\w@./-])(?:[\w-]+\.)+[a-zA-Z]{2,}(?:/[^\s<>\"']*)?"
)


def validate_youtube_url(value):
    try:
        url = urlsplit(value)
        valid = (
            url.scheme.lower() in {"http", "https"}
            and url.hostname in YOUTUBE_HOSTS
            and url.username is None
            and url.password is None
            and url.port is None
        )
    except ValueError:
        valid = False
    if not valid:
        raise serializers.ValidationError("Разрешены только ссылки на youtube.com.")


def validate_material_text(value):
    for match in LINK_PATTERN.finditer(value):
        link = match.group().rstrip(".,;:!?)]}")
        if "://" not in link:
            link = "https://" + link
        validate_youtube_url(link)
    return value
