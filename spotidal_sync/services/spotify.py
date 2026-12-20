import os

import spotipy
from dotenv import load_dotenv
from spotipy.oauth2 import SpotifyOAuth

from spotidal_sync.models import Playlist, Track
from spotidal_sync.services.base import StreamingService
from spotidal_sync.terminal import Color


class SpotifyHelper(StreamingService):
    @property
    def service_id(self) -> str:
        return "spotify"

    def __init__(self) -> None:
        load_dotenv(override=True)
        self.sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=os.environ["SPOT_CLIENT_ID"],
                client_secret=os.environ["SPOT_CLIENT_SECRET"],
                redirect_uri="http://127.0.0.1:8084",
                scope=(
                    "playlist-read-private playlist-modify-private "
                    "playlist-read-collaborative playlist-modify-public "
                    "user-library-read user-library-modify"
                ),
                open_browser=False,
            ),
            requests_timeout=10,
            retries=5,
        )

    def create_playlist(self, name: str) -> str:
        playlist = self.sp.user_playlist_create(
            user=self.sp.me()["id"], name=name, public=False
        )
        return playlist["id"]

    def get_playlists(self) -> list[Playlist]:
        playlists = []
        max_playlists = int(os.environ["MAX_PLAYLIST_COUNT"])
        current_user_id = self.sp.me()["id"]
        for offset in range(0, max_playlists, 50):
            results = self.sp.current_user_playlists(limit=50, offset=offset)
            for item in results["items"]:
                if item is not None and item["owner"]["id"] == current_user_id:
                    playlists.append({"name": item["name"], "id": item["id"]})
        return playlists

    def spotify_get_user_playlists(self) -> list[Playlist]:
        return self.get_playlists()

    def search_song(self, song: str, artist: str) -> list[Track]:
        results = self.sp.search(
            q="artist:" + artist + " track:" + song, type="track", limit=7
        )
        tracks = []
        for track in results["tracks"]["items"]:
            if not track["is_playable"]:
                continue
            tracks.append(
                {
                    "id": track["id"],
                    "title": track["name"],
                    "artist": track["artists"][0]["name"],
                    "album": track["album"]["name"],
                    "popularity": track["popularity"],
                }
            )
        return tracks

    def get_liked_songs(self) -> list[Track]:
        print(Color.PURPLE, "Obtaining Spotify <3-Songs...", Color.END)
        tracks = []
        for offset in range(0, 4000, 50):
            results = self.sp.current_user_saved_tracks(limit=50, offset=offset)
            for item in results["items"]:
                if item is None or item["track"] is None:
                    continue
                track = item["track"]
                tracks.append(
                    {
                        "id": track["id"],
                        "title": track["name"],
                        "artist": track["artists"][0]["name"],
                        "album": track["album"]["name"],
                        "popularity": track["popularity"],
                    }
                )
        return tracks

    def add_song_to_liked_songs(self, song_id: str) -> None:
        self.sp.current_user_saved_tracks_add([song_id])

    def add_song_to_playlist(self, playlist_id: str, song_id: str) -> None:
        self.sp.user_playlist_add_tracks(
            user=self.sp.me()["id"], playlist_id=playlist_id, tracks=[song_id]
        )

    def get_playlist(self, playlist_id: str) -> list[Track]:
        print(Color.PURPLE, "Obtaining Spotify playlist...", Color.END)
        tracks = []
        for offset in range(0, 8000, 50):
            playlist = self.sp.playlist_tracks(
                playlist_id=playlist_id, limit=50, offset=offset
            )
            for item in playlist["items"]:
                if item is None or item["track"] is None:
                    continue

                track = item["track"]
                artists = [artist["name"] for artist in track["artists"] if artist]
                tracks.append(
                    {
                        "id": track["id"],
                        "title": track["name"],
                        "artist": ", ".join(artists),
                    }
                )
        return tracks

    def spotify_get_playlist(self, playlist_id: str) -> list[Track]:
        return self.get_playlist(playlist_id)
