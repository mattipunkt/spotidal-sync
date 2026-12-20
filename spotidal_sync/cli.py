from collections.abc import Callable

from spotidal_sync.playlist_selection import select_option_interactively
from spotidal_sync.services import (
    QobuzHelper,
    SpotifyHelper,
    StreamingService,
    TidalHelper,
)
from spotidal_sync.syncer import Syncer

SERVICE_FACTORIES: dict[str, Callable[[], StreamingService]] = {
    "Spotify": SpotifyHelper,
    "TIDAL": TidalHelper,
    "Qobuz": QobuzHelper,
}


def main(
    *,
    syncer_factory: Callable[[StreamingService, StreamingService], Syncer] = Syncer,
) -> None:
    source_name = select_option_interactively(
        "Choose source service", list(SERVICE_FACTORIES)
    )
    if source_name is None:
        return

    target_name = select_option_interactively(
        "Choose target service",
        [name for name in SERVICE_FACTORIES if name != source_name],
    )
    if target_name is None:
        return

    include_liked_songs = select_option_interactively(
        "Sync liked songs?", ["Yes", "No"]
    )
    if include_liked_songs is None:
        return

    source_service = SERVICE_FACTORIES[source_name]()
    target_service = SERVICE_FACTORIES[target_name]()
    syncer = syncer_factory(source_service, target_service)
    direction = f"{source_service.service_id}_to_{target_service.service_id}"
    syncer.perform_one_way_sync(
        direction,
        select_playlists=True,
        include_liked_songs=include_liked_songs == "Yes",
    )

