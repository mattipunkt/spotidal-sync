import re
from typing import NotRequired, TypedDict


class Track(TypedDict):
    id: str
    title: str
    artist: str
    album: NotRequired[str]
    popularity: NotRequired[int]
    top_hit: NotRequired[bool]


class Playlist(TypedDict):
    id: str
    name: str
    hash: NotRequired[str]


REMASTERED_REGEX = (
    r"(?i)(\s*-\s*.*?(?:Remaster|Mix).*$|"
    r"\s*\[.*?(?:Remaster|Mix).*?\]|"
    r"\s*\(.*?(?:Remaster|Mix).*?\))"
)


def normalize_title(title: str, *, strip_punctuation: bool = False) -> str:
    normalized = re.sub(REMASTERED_REGEX, r"\1", title).lower()
    if strip_punctuation:
        normalized = re.sub(r"[^A-Za-z0-9]+", "", normalized)
    return normalized
