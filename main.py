from spotidal_sync import (
    Playlist,
    QobuzHelper,
    SpotifyHelper,
    StreamingService,
    Syncer,
    TidalHelper,
    Track,
)
from spotidal_sync.cli import main as _run_cli
from spotidal_sync.models import REMASTERED_REGEX as remastered_regex
from spotidal_sync.playlist_selection import select_playlists_interactively
from spotidal_sync.terminal import Color as color

__all__ = [
    "Playlist",
    "QobuzHelper",
    "SpotifyHelper",
    "StreamingService",
    "Syncer",
    "TidalHelper",
    "Track",
    "color",
    "main",
    "remastered_regex",
    "select_playlists_interactively",
]


def main() -> None:
    _run_cli(syncer_factory=Syncer)


if __name__ == "__main__":
    main()
