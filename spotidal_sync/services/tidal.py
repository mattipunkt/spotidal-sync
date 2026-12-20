import hashlib
from pathlib import Path

import tidalapi

from spotidal_sync.models import Playlist, Track
from spotidal_sync.services.base import StreamingService
from spotidal_sync.terminal import Color


def _hash_tracks(tracks: list[Track]) -> str:
    return hashlib.sha256(str(tracks).encode()).hexdigest()


class TidalHelper(StreamingService):
    @property
    def service_id(self) -> str:
        return "tidal"

    def __init__(self) -> None:
        self.session = tidalapi.Session()
        self.session.login_session_file(Path("tidal-session-oauth.json"))

    def search_song(self, song: str, artist: str) -> list[Track]:
        results = self.session.search(
            song + " " + artist, [tidalapi.media.Track], limit=15
        )
        tracks = []
        for track in results["tracks"]:
            tracks.append(
                {
                    "id": track.id,
                    "title": track.name,
                    "artist": track.artist.name,
                    "album": track.album.name,
                    "popularity": track.popularity,
                    "top_hit": track is results["top_hit"],
                }
            )
        return tracks

    def get_liked_songs(self) -> list[Track]:
        print(Color.PURPLE, "Obtaining TIDAL <3-Songs...", Color.END)
        tracks = []
        for offset in range(0, 8000, 1000):
            for track in self.session.user.favorites.tracks(
                limit=1000, offset=offset
            ):
                tracks.append(
                    {
                        "id": track.id,
                        "title": track.name,
                        "artist": track.artist.name,
                        "album": track.album.name,
                        "popularity": track.popularity,
                    }
                )
        return tracks

    def get_playlists(self) -> list[Playlist]:
        playlists = []
        for playlist in self.session.user.playlists():
            tracks = [
                {
                    "id": track.id,
                    "title": track.name,
                    "artist": track.artist.name,
                }
                for track in playlist.tracks()
            ]
            playlists.append(
                {
                    "id": playlist.id,
                    "name": playlist.name,
                    "hash": _hash_tracks(tracks),
                }
            )
        return playlists

    def add_song_to_playlist(self, playlist_id: str, song_id: str) -> None:
        self.session.playlist(playlist_id).add([song_id])

    def add_song_to_liked_songs(self, song_id: str) -> None:
        self.session.user.favorites.add_track(song_id)

    def get_playlist(self, playlist_id: str) -> list[Track]:
        print(Color.PURPLE, "Obtaining TIDAL playlist...", Color.END)
        playlist = self.session.playlist(playlist_id)
        tracks = []
        for offset in range(0, 8000, 1000):
            for track in playlist.tracks(limit=1000, offset=offset):
                tracks.append(
                    {
                        "id": track.id,
                        "title": track.name,
                        "artist": track.artist.name,
                    }
                )
        return tracks

    def create_playlist(self, name: str) -> str:
        playlist = self.session.user.create_playlist(
            title=name, description="Created by SpoTIDAL"
        )
        return playlist.id
