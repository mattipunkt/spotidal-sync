import re

from rapidfuzz.distance import Jaro

from spotidal_sync.matching import choose_search_result, find_existing_track
from spotidal_sync.models import Playlist, Track, normalize_title
from spotidal_sync.playlist_selection import select_playlists_interactively
from spotidal_sync.services import SpotifyHelper, StreamingService, TidalHelper
from spotidal_sync.terminal import Color


class Syncer:
    def __init__(
        self,
        service_a: StreamingService | None = None,
        service_b: StreamingService | None = None,
    ) -> None:
        print(
            """
 ▗▄▄▖▄▄▄▄   ▄▄▄▗▄▄▄▖▄    ▐▌▗▞▀▜▌█
▐▌   █   █ █   █ █  ▄    ▐▌▝▚▄▟▌█
 ▝▀▚▖█▄▄▄▀ ▀▄▄▄▀ █  █ ▗▞▀▜▌     █
▗▄▄▞▘█           █  █ ▝▚▄▟▌     █
     ▀
            """
        )
        self.service_a = service_a if service_a is not None else SpotifyHelper()
        self.service_b = service_b if service_b is not None else TidalHelper()
        if self.service_a.service_id == self.service_b.service_id:
            raise ValueError("Streaming services must have different service IDs")

    def _normalize_direction(self, direction: str) -> str:
        service_a_id = self.service_a.service_id
        service_b_id = self.service_b.service_id
        directions = {
            "both": "both",
            "a_to_b": "a_to_b",
            "b_to_a": "b_to_a",
            f"{service_a_id}_to_{service_b_id}": "a_to_b",
            f"{service_b_id}_to_{service_a_id}": "b_to_a",
        }
        if service_a_id == "spotify" and service_b_id == "tidal":
            directions["spotify_to_tidal"] = "a_to_b"
            directions["tidal_to_spotify"] = "b_to_a"
        try:
            return directions[direction]
        except KeyError:
            raise ValueError(f"Unsupported sync direction: {direction}") from None

    @staticmethod
    def _playlist_id_key(service: StreamingService) -> str:
        return f"{service.service_id}_id"

    def sync_existing_playlists(
        self, direction: str = "both", select_playlists: bool = False
    ) -> list[dict[str, str]]:
        print(
            """
##############################
Starting playlist sync...
##############################
            """
        )
        direction = self._normalize_direction(direction)
        if direction == "both":
            return self._sync_playlists_both_directions()

        if direction == "a_to_b":
            source_service, target_service = self.service_a, self.service_b
            similarity_threshold = 0.75
        else:
            source_service, target_service = self.service_b, self.service_a
            similarity_threshold = 0.8

        source_playlists = source_service.get_playlists()
        if select_playlists:
            source_playlists = select_playlists_interactively(source_playlists)
        target_playlists = target_service.get_playlists()
        source_name = source_service.service_id.upper()
        target_name = target_service.service_id.upper()
        print(f"===== Syncing {source_name} Playlists to {target_name} =====")

        playlist_ids = []
        for source_playlist in source_playlists:
            print(f"\nSearching for {source_playlist['name']} on {target_name}")
            target_playlist = self._find_playlist(
                source_playlist, target_playlists, similarity_threshold
            )
            if target_playlist is None:
                print(
                    Color.RED
                    + f"No Match found: Creating playlist on {target_name}! "
                    + f"({source_playlist['name']})"
                    + Color.END
                )
                target_playlist_id = target_service.create_playlist(
                    source_playlist["name"]
                )
                target_playlists.append(
                    {"id": target_playlist_id, "name": source_playlist["name"]}
                )
            else:
                target_playlist_id = target_playlist["id"]

            playlist_ids.append(
                {
                    self._playlist_id_key(source_service): source_playlist["id"],
                    self._playlist_id_key(target_service): target_playlist_id,
                }
            )
        print(Color.BOLD + "Finished playlist sync!" + Color.END)
        return playlist_ids

    def _find_playlist(
        self,
        source_playlist: Playlist,
        target_playlists: list[Playlist],
        similarity_threshold: float,
    ) -> Playlist | None:
        exact_match = next(
            (
                playlist
                for playlist in target_playlists
                if playlist["name"] == source_playlist["name"]
            ),
            None,
        )
        if exact_match is not None:
            return exact_match

        for playlist in target_playlists:
            similarity = Jaro.similarity(source_playlist["name"], playlist["name"])
            if similarity > similarity_threshold:
                print(Color.GREEN + f"Found Match: {playlist['name']}" + Color.END)
                print("Similarity:", similarity)
                return playlist
        return None

    def _sync_playlists_both_directions(self) -> list[dict[str, str]]:
        service_a_playlists = self.service_a.get_playlists()
        service_b_playlists = self.service_b.get_playlists()
        service_a_key = self._playlist_id_key(self.service_a)
        service_b_key = self._playlist_id_key(self.service_b)
        playlists = []

        for service_a_playlist in service_a_playlists:
            target_playlist = next(
                (
                    playlist
                    for playlist in service_b_playlists
                    if Jaro.similarity(service_a_playlist["name"], playlist["name"])
                    > 0.75
                ),
                None,
            )
            target_id = (
                target_playlist["id"]
                if target_playlist is not None
                else self.service_b.create_playlist(service_a_playlist["name"])
            )
            playlists.append(
                {
                    service_a_key: service_a_playlist["id"],
                    service_b_key: target_id,
                }
            )

        for service_b_playlist in service_b_playlists:
            existing_playlist = None
            for service_a_playlist in service_a_playlists:
                if (
                    Jaro.similarity(
                        service_a_playlist["name"], service_b_playlist["name"]
                    )
                    > 0.8
                ):
                    existing_playlist = service_a_playlist
            if existing_playlist is None:
                new_playlist_id = self.service_a.create_playlist(
                    service_b_playlist["name"]
                )
                playlists.append(
                    {
                        service_a_key: new_playlist_id,
                        service_b_key: service_b_playlist["id"],
                    }
                )
        print(Color.BOLD + "Finished playlist sync!" + Color.END)
        return playlists

    def sync_playlist_songs(
        self,
        service_a_playlist_id: str,
        service_b_playlist_id: str,
        liked_songs: bool,
        direction: str = "both",
    ) -> None:
        direction = self._normalize_direction(direction)
        if liked_songs:
            print(
                """
##############################
Starting <3-Songs sync...
##############################
                """
            )
            service_a_tracks = self.service_a.get_liked_songs()
            service_b_tracks = self.service_b.get_liked_songs()
        else:
            print(
                """
##############################
Starting playlist sync...
##############################
                """
            )
            service_a_tracks = self.service_a.get_playlist(service_a_playlist_id)
            service_b_tracks = self.service_b.get_playlist(service_b_playlist_id)

        stats_a = {"Added": 0, "Found": 0, "Failed": 0}
        stats_b = {"Added": 0, "Found": 0, "Failed": 0}
        if direction in ("both", "b_to_a"):
            print(
                f"\n***********************\n"
                f"FROM {self.service_b.service_id.upper()} "
                f"TO {self.service_a.service_id.upper()}\n"
                "***********************"
            )
            stats_a = self._sync_track_direction(
                self.service_a,
                service_b_tracks,
                service_a_tracks,
                service_a_playlist_id,
                liked_songs,
                strip_punctuation=False,
            )
        if direction in ("both", "a_to_b"):
            print(
                f"\n***********************\n"
                f"FROM {self.service_a.service_id.upper()} "
                f"TO {self.service_b.service_id.upper()}\n"
                "***********************"
            )
            stats_b = self._sync_track_direction(
                self.service_b,
                service_a_tracks,
                service_b_tracks,
                service_b_playlist_id,
                liked_songs,
                strip_punctuation=True,
            )

        print("\n" + Color.BOLD + "Finished playlist sync!" + Color.END + "\n")
        for service, stats in (
            (self.service_b, stats_b),
            (self.service_a, stats_a),
        ):
            for stat, count in stats.items():
                print(
                    Color.CYAN,
                    f"{service.service_id.upper()} - {stat}:",
                    Color.END,
                    count,
                )

    def _sync_track_direction(
        self,
        target_service: StreamingService,
        source_tracks: list[Track],
        target_tracks: list[Track],
        target_playlist_id: str,
        liked_songs: bool,
        *,
        strip_punctuation: bool,
    ) -> dict[str, int]:
        stats = {"Added": 0, "Found": 0, "Failed": 0}
        for source_track in source_tracks:
            existing_track = find_existing_track(
                source_track,
                target_tracks,
                strip_punctuation=strip_punctuation,
            )
            if existing_track is not None:
                print(
                    Color.GREEN,
                    f"{target_service.service_id.upper()}: "
                    f"Track already present: {source_track['title']} "
                    f"by {source_track['artist']}",
                    Color.END,
                )
                stats["Found"] += 1
                continue

            search_title = normalize_title(source_track["title"])
            search_title = re.sub(
                r"\(feat\. .*?\)",
                "",
                search_title,
            ).strip()
            print(
                Color.CYAN,
                f"{target_service.service_id.upper()}: Searching for "
                f"{search_title} by {source_track['artist']}",
                Color.END,
            )
            results = target_service.search_song(
                search_title, source_track["artist"].lower()
            )

            selected_track = choose_search_result(source_track, results)
            if selected_track is None:
                print(
                    Color.RED,
                    f"No matching track found on {target_service.service_id}: "
                    f"{source_track['title']} by {source_track['artist']}",
                    Color.END,
                )
                stats["Failed"] += 1
                continue

            if liked_songs:
                target_service.add_song_to_liked_songs(selected_track["id"])
            else:
                target_service.add_song_to_playlist(
                    target_playlist_id, selected_track["id"]
                )
            print(
                Color.GREEN,
                f"Added {source_track['title']} to {target_service.service_id.upper()}",
                Color.END,
            )
            stats["Added"] += 1
        return stats

    def sync_liked_songs(self, direction: str = "both") -> None:
        self.sync_playlist_songs("", "", True, direction)

    def perform_full_sync(self) -> None:
        self.sync_liked_songs()
        playlists = self.sync_existing_playlists()
        for playlist in playlists:
            self.sync_playlist_songs(
                playlist[self._playlist_id_key(self.service_a)],
                playlist[self._playlist_id_key(self.service_b)],
                False,
            )

    def perform_one_way_sync(
        self,
        direction: str,
        select_playlists: bool = False,
        include_liked_songs: bool = True,
    ) -> None:
        normalized_direction = self._normalize_direction(direction)
        if normalized_direction == "both":
            raise ValueError("One-way sync requires a single sync direction")

        playlists = self.sync_existing_playlists(direction, select_playlists)
        for playlist in playlists:
            self.sync_playlist_songs(
                playlist[self._playlist_id_key(self.service_a)],
                playlist[self._playlist_id_key(self.service_b)],
                False,
                direction,
            )
        if include_liked_songs:
            self.sync_liked_songs(direction)
