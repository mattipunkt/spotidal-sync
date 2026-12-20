# SpoTiDAL-Sync
Sync all your Spotify-Likes and Playlist with TIDAL. 

This tool can be used once to transfer all data to TIDAL (or to Spotify), but can also be used with a cron job, to have two synced streaming service librarys.

## Installation
Modify the .env-File with your Spotify Developer Data. ![You can get them here](https://developer.spotify.com/documentation/web-api/tutorials/getting-started)

At redirect URL type `http://127.0.0.1:8084`

**Important**: You have to set the number of your playlists in MAX_PLAYLIST_COUNT (in multiples of 50, so for example, if you have 142 playlists you should set the environment variable to 150 or 200, do so as you like). This is due to Spotify may responses your requests with timeouts and then the application can't do shit. You should really this much higher than your playlist count.

**Limits**:

Number of Playlists: You set yourself

Number of Songs in Playlist: 8000 *This also applies to liked-songs*


Then, run the following commands in your shell:
```bash
mkdir /opt/spotidal-sync
cd /opt/spotidal-sync # or every other folder you want to have the app saved

python3 -m venv venv
source venv/bin/activate # or activate.fish if you don't use bash
pip install -r requirements.txt
python3 main.py # run the program

```

### First Run
When running for the first time, the terminal UI lets you choose a source
service, a different target service, whether to sync liked songs, and which
playlists to sync. Spotify, TIDAL, and Qobuz are available. Existing playlists
with the same name are reused instead of creating duplicates.

Use the arrow keys to navigate, Enter to confirm, and `q` or Escape to cancel
the current choice. In the playlist checklist, Space toggles a playlist, `a`
selects all, `n` selects none, and Enter starts the sync with the selection.

## Adding a streaming service

Implement `StreamingService` from `spotidal_sync.services.base` and provide its
standard methods:
`get_playlists`, `get_playlist`, `get_liked_songs`, `search_song`,
`create_playlist`, `add_song_to_playlist`, and `add_song_to_liked_songs`.
Also define a unique `service_id` property. Playlist entries must contain `id`
and `name`; track entries must contain `id`, `title`, and `artist`. Search
results may additionally provide `album`, `popularity`, and `top_hit`.

Pass an instance of the new helper and an existing helper to `Syncer`. The
service IDs are used in direction names (`service_id_to_service_id`), and in
playlist ID keys returned by `sync_existing_playlists`:

```python
from spotidal_sync import SpotifyHelper, Syncer

syncer = Syncer(MyStreamingService(), SpotifyHelper())
syncer.perform_one_way_sync("my_service_to_spotify")
```

The terminal UI offers Spotify, TIDAL, and Qobuz. Configure a custom pair in
code by passing the new service and another helper to `Syncer`.

## TODO
- [] Make application faster (hashes on playlists, if hash stays the same, no resync)
- [] Make application more customizable. Currently all personal playlists get synced, but maybe someone also wants to sync a playlist not created by himself