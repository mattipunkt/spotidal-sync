from abc import ABC, abstractmethod

from spotidal_sync.models import Playlist, Track


class StreamingService(ABC):
    @property
    @abstractmethod
    def service_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_playlists(self) -> list[Playlist]:
        raise NotImplementedError

    @abstractmethod
    def get_playlist(self, playlist_id: str) -> list[Track]:
        raise NotImplementedError

    @abstractmethod
    def get_liked_songs(self) -> list[Track]:
        raise NotImplementedError

    @abstractmethod
    def search_song(self, song: str, artist: str) -> list[Track]:
        raise NotImplementedError

    @abstractmethod
    def create_playlist(self, name: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def add_song_to_playlist(self, playlist_id: str, song_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def add_song_to_liked_songs(self, song_id: str) -> None:
        raise NotImplementedError
