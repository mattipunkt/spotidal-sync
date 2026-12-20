import unittest
import curses
from unittest.mock import Mock, call, patch

from main import (
    QobuzHelper,
    SpotifyHelper,
    StreamingService,
    Syncer,
    TidalHelper,
    main,
    select_playlists_interactively,
)
from spotidal_sync.playlist_selection import select_option_interactively


class SyncDirectionTests(unittest.TestCase):
    def setUp(self):
        self.syncer = Syncer.__new__(Syncer)
        self.syncer.service_a = Mock()
        self.syncer.service_a.service_id = "spotify"
        self.syncer.service_b = Mock()
        self.syncer.service_b.service_id = "tidal"

    def test_platform_helpers_implement_the_streaming_service_interface(self):
        self.assertTrue(issubclass(SpotifyHelper, StreamingService))
        self.assertTrue(issubclass(TidalHelper, StreamingService))
        self.assertTrue(issubclass(QobuzHelper, StreamingService))
        self.assertFalse(SpotifyHelper.__abstractmethods__)
        self.assertFalse(TidalHelper.__abstractmethods__)
        self.assertFalse(QobuzHelper.__abstractmethods__)

    def test_qobuz_has_a_unique_id_and_creates_private_playlists(self):
        qobuz = QobuzHelper.__new__(QobuzHelper)
        qobuz.qbz = Mock()
        qobuz.qbz.create_playlist.return_value.id = "qobuz-playlist"

        self.assertEqual(qobuz.service_id, "qobuz")
        self.assertEqual(qobuz.create_playlist("Road Trip"), "qobuz-playlist")
        qobuz.qbz.create_playlist.assert_called_once_with(
            "Road Trip", description="Created by SpoTIDAL", is_public=False
        )

    def test_syncer_accepts_additional_streaming_service_implementations(self):
        source = Mock()
        source.service_id = "new_service"
        source.get_playlists.return_value = [{"id": "source-id", "name": "Road Trip"}]
        target = Mock()
        target.service_id = "other_service"
        target.get_playlists.return_value = []
        target.create_playlist.return_value = "target-id"

        syncer = Syncer(source, target)

        playlists = syncer.sync_existing_playlists("new_service_to_other_service")

        self.assertEqual(
            playlists,
            [{"new_service_id": "source-id", "other_service_id": "target-id"}],
        )
        target.create_playlist.assert_called_once_with("Road Trip")

    def test_tidal_playlist_with_same_name_is_reused(self):
        self.syncer.service_b.get_playlists.return_value = [
            {"id": "tidal-id", "name": "Road Trip"}
        ]
        self.syncer.service_a.get_playlists.return_value = [
            {"id": "spotify-id", "name": "Road Trip"}
        ]

        playlists = self.syncer.sync_existing_playlists("tidal_to_spotify")

        self.syncer.service_a.create_playlist.assert_not_called()
        self.assertEqual(
            playlists, [{"spotify_id": "spotify-id", "tidal_id": "tidal-id"}]
        )

    def test_spotify_playlist_with_same_name_is_reused(self):
        self.syncer.service_b.get_playlists.return_value = [
            {"id": "tidal-id", "name": "Road Trip"}
        ]
        self.syncer.service_a.get_playlists.return_value = [
            {"id": "spotify-id", "name": "Road Trip"}
        ]

        playlists = self.syncer.sync_existing_playlists("spotify_to_tidal")

        self.syncer.service_b.create_playlist.assert_not_called()
        self.assertEqual(
            playlists, [{"spotify_id": "spotify-id", "tidal_id": "tidal-id"}]
        )

    def test_one_way_selection_precedes_target_load_and_sync(self):
        events = []
        self.syncer.service_b.get_playlists.side_effect = lambda: (
            events.append("source")
            or [
                {"id": "tidal-id", "name": "Road Trip"},
                {"id": "unselected-id", "name": "Other"},
            ]
        )
        self.syncer.service_a.get_playlists.side_effect = lambda: (
            events.append("target")
            or [{"id": "spotify-id", "name": "Road Trip"}]
        )
        self.syncer.sync_liked_songs = Mock(
            side_effect=lambda direction: events.append("liked-songs")
        )
        self.syncer.sync_playlist_songs = Mock(
            side_effect=lambda *args: events.append("playlist-songs")
        )

        def select_first(playlists):
            events.append("selection")
            return playlists[:1]

        with patch(
            "spotidal_sync.syncer.select_playlists_interactively",
            side_effect=select_first,
        ):
            self.syncer.perform_one_way_sync(
                "tidal_to_spotify", select_playlists=True
            )

        self.assertEqual(
            events,
            ["source", "selection", "target", "playlist-songs", "liked-songs"],
        )
        self.syncer.service_a.create_playlist.assert_not_called()
        self.syncer.sync_playlist_songs.assert_called_once_with(
            "spotify-id", "tidal-id", False, "tidal_to_spotify"
        )

    def test_one_way_sync_can_skip_liked_songs(self):
        self.syncer.service_a.get_playlists.return_value = []
        self.syncer.service_b.get_playlists.return_value = []
        self.syncer.sync_liked_songs = Mock()

        self.syncer.perform_one_way_sync(
            "spotify_to_tidal", include_liked_songs=False
        )

        self.syncer.sync_liked_songs.assert_not_called()

    def test_full_sync_does_not_prompt_for_playlist_selection(self):
        self.syncer.service_b.get_playlists.return_value = []
        self.syncer.service_a.get_playlists.return_value = []

        with patch("builtins.input") as input_mock:
            self.syncer.sync_existing_playlists("both", select_playlists=True)

        input_mock.assert_not_called()

    def test_playlist_selection_tui_toggles_and_returns_checked_playlists(self):
        playlists = [
            {"id": "one", "name": "First"},
            {"id": "two", "name": "Second"},
        ]
        screen = Mock()
        screen.getmaxyx.return_value = (10, 80)
        screen.getch.side_effect = [ord(" "), curses.KEY_DOWN, 10]

        def run_dialog(dialog, available_playlists):
            return dialog(screen, available_playlists)

        with patch(
            "spotidal_sync.playlist_selection.curses.wrapper",
            side_effect=run_dialog,
        ):
            selected = select_playlists_interactively(playlists)

        self.assertEqual(selected, [playlists[1]])

    def test_option_selection_tui_returns_highlighted_option(self):
        screen = Mock()
        screen.getmaxyx.return_value = (10, 80)
        screen.getch.side_effect = [curses.KEY_DOWN, 10]

        with patch(
            "spotidal_sync.playlist_selection.curses.wrapper",
            side_effect=lambda dialog, title, options: dialog(
                screen, title, options
            ),
        ):
            selected = select_option_interactively("Choose target", ["A", "B"])

        self.assertEqual(selected, "B")

    @patch("spotidal_sync.cli.select_option_interactively")
    @patch("main.Syncer")
    def test_cli_selects_services_and_liked_songs_interactively(
        self, syncer_class, select_option
    ):
        source = Mock()
        source.service_id = "spotify"
        target = Mock()
        target.service_id = "qobuz"
        select_option.side_effect = ["Spotify", "Qobuz", "No"]

        with patch.dict(
            "spotidal_sync.cli.SERVICE_FACTORIES",
            {
                "Spotify": Mock(return_value=source),
                "Qobuz": Mock(return_value=target),
            },
            clear=True,
        ):
            main()

        select_option.assert_has_calls(
            [
                call("Choose source service", ["Spotify", "Qobuz"]),
                call("Choose target service", ["Qobuz"]),
                call("Sync liked songs?", ["Yes", "No"]),
            ]
        )
        syncer_class.assert_called_once_with(source, target)
        syncer_class.return_value.perform_one_way_sync.assert_called_once_with(
            "spotify_to_qobuz",
            select_playlists=True,
            include_liked_songs=False,
        )

    def test_tidal_to_spotify_does_not_add_tracks_to_tidal(self):
        self.syncer.service_b.get_playlist.return_value = [
            {"id": "tidal-track", "title": "Song", "artist": "Artist"}
        ]
        self.syncer.service_a.get_playlist.return_value = []
        self.syncer.service_a.search_song.return_value = [
            {
                "id": "spotify-track",
                "title": "Song",
                "artist": "Artist",
            }
        ]

        self.syncer.sync_playlist_songs(
            "spotify-id", "tidal-id", False, "tidal_to_spotify"
        )

        self.syncer.service_a.add_song_to_playlist.assert_called_once_with(
            "spotify-id", "spotify-track"
        )
        self.syncer.service_b.search_song.assert_not_called()
        self.syncer.service_b.add_song_to_playlist.assert_not_called()

    def test_spotify_to_tidal_does_not_add_tracks_to_spotify(self):
        self.syncer.service_a.get_playlist.return_value = [
            {"id": "spotify-track", "title": "Song", "artist": "Artist"}
        ]
        self.syncer.service_b.get_playlist.return_value = []
        self.syncer.service_b.search_song.return_value = [
            {
                "id": "tidal-track",
                "title": "Song",
                "artist": "Artist",
            }
        ]

        self.syncer.sync_playlist_songs(
            "spotify-id", "tidal-id", False, "spotify_to_tidal"
        )

        self.syncer.service_b.add_song_to_playlist.assert_called_once_with(
            "tidal-id", "tidal-track"
        )
        self.syncer.service_a.search_song.assert_not_called()
        self.syncer.service_a.add_song_to_playlist.assert_not_called()


class SpotifyUnavailableTrackTests(unittest.TestCase):
    def setUp(self):
        self.spotify = SpotifyHelper.__new__(SpotifyHelper)
        self.spotify.sp = Mock()

    def test_playlist_skips_unavailable_tracks(self):
        self.spotify.sp.playlist_tracks.side_effect = lambda **kwargs: {
            "items": [
                None,
                {"track": None},
                {
                    "track": {
                        "id": "spotify-track",
                        "name": "Song",
                        "artists": [None, {"name": "Artist"}],
                    }
                },
            ]
            if kwargs["offset"] == 0
            else []
        }

        tracks = self.spotify.get_playlist("playlist-id")

        self.assertEqual(
            tracks,
            [{"id": "spotify-track", "title": "Song", "artist": "Artist"}],
        )

    def test_liked_songs_skip_unavailable_tracks(self):
        self.spotify.sp.current_user_saved_tracks.side_effect = (
            lambda **kwargs: {
                "items": [
                    {"track": None},
                    {
                        "track": {
                            "id": "spotify-track",
                            "name": "Song",
                            "artists": [{"name": "Artist"}],
                            "album": {"name": "Album"},
                            "popularity": 10,
                        }
                    },
                ]
            }
            if kwargs["offset"] == 0
            else {"items": []}
        )

        tracks = self.spotify.get_liked_songs()

        self.assertEqual(
            tracks,
            [
                {
                    "id": "spotify-track",
                    "title": "Song",
                    "artist": "Artist",
                    "album": "Album",
                    "popularity": 10,
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
