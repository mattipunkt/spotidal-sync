from pyqobuz import client
from pyqobuz.models.track import Track as QbzTrack
from httpx import HTTPStatusError

import os
import hashlib
from dotenv import load_dotenv

from spotidal_sync.models import Playlist, Track
from spotidal_sync.services.base import StreamingService
from spotidal_sync.terminal import Color

load_dotenv(override=True)


def _hash_tracks(tracks: list[Track]) -> str:
    return hashlib.sha256(str(tracks).encode()).hexdigest()


class QobuzHelper(StreamingService):
    @property
    def service_id(self) -> str:
        return "qobuz"

    def __init__(self) -> None:
        self.qbz = client.QobuzClient(
            os.getenv("QBZ_APPID", ""), os.getenv("QBZ_USER_TOKEN")
        )

    def search_song(self, song: str, artist: str) -> list[Track]:
        results: list[QbzTrack] = self.qbz.search_tracks(
            f"{song.lower()} {artist.lower()}"
        )
        tracks = []
        for track in results:
            if track.streamable is False or track.performer is None:
                continue
            tracks.append(
                {
                    "id": track.id,
                    "title": track.title,
                    "artist": track.performer.name,
                }
            )
        return tracks

    def get_liked_songs(self) -> list[Track]:
        print(Color.PURPLE, "Obtaining Qobuz <3-Songs...", Color.END)
        tracks = []
        for track in self.qbz.get_favorite_tracks():
            print(track)
            tracks.append(
                {
                    "id": track.id,
                    "title": track.title,
                    "artist": track.artists[0].name,
                }
            )
        return tracks

    def get_playlists(self) -> list[Playlist]:
        playlists = []
        for playlist in self.qbz.get_user_playlists():
            tracks = [
                {
                    "id": track.id,
                    "title": track.title,
                    "artist": track.performer.name,
                }
                for track in self.qbz.get_playlist_tracks(playlist)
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
        try:
            self.qbz.add_track_to_playlist(str(playlist_id), str(song_id))
        except HTTPStatusError:
            print(
                Color.RED,
                "Error while adding song to playlist: ",
                Color.END,
                playlist_id,
                song_id,
            )

    def add_song_to_liked_songs(self, song_id: str) -> None:
        self.qbz.add_to_favorites(track_ids=str(song_id))

    def get_playlist(self, playlist_id: str) -> list[Track]:
        print(Color.PURPLE, "Obtaining Qobuz playlist...", Color.END)
        playlist = self.qbz.get_playlist_tracks(str(playlist_id))
        tracks = []
        for track in playlist:
            tracks.append(
                {
                    "id": track.id,
                    "title": track.title,
                    "artist": track.performer.name,
                }
            )
        return tracks

    def create_playlist(self, name: str) -> str:
        playlist = self.qbz.create_playlist(
            name, description="Created by SpoTIDAL", is_public=False
        )
        return playlist.id
