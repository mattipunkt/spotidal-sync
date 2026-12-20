from rapidfuzz.distance import Jaro

from spotidal_sync.models import Track, normalize_title


def track_similarity(
    left: Track, right: Track, *, strip_punctuation: bool = False
) -> tuple[float, float]:
    title_similarity = Jaro.similarity(
        normalize_title(left["title"], strip_punctuation=strip_punctuation),
        normalize_title(right["title"], strip_punctuation=strip_punctuation),
    )
    artist_similarity = Jaro.similarity(
        str(left["artist"]).lower(), str(right["artist"]).lower()
    )
    return title_similarity, artist_similarity


def find_existing_track(
    source: Track,
    destination: list[Track],
    *,
    strip_punctuation: bool,
    title_threshold: float = 0.75,
    artist_threshold: float = 0.6,
) -> Track | None:
    for track in destination:
        title_similarity, artist_similarity = track_similarity(
            source, track, strip_punctuation=strip_punctuation
        )
        if (
            title_similarity > title_threshold
            and artist_similarity > artist_threshold
        ):
            return track
    return None


def choose_search_result(source: Track, results: list[Track]) -> Track | None:
    if not results:
        return None

    if any("top_hit" in track for track in results):
        return _choose_top_hit_result(source, results)
    if any("popularity" in track for track in results):
        return _choose_popular_result(source, results)
    return _choose_closest_result(source, results)


def _choose_popular_result(source: Track, results: list[Track]) -> Track | None:
    best_track = None
    best_popularity = -1
    for track in results:
        title_similarity, artist_similarity = track_similarity(
            source, track, strip_punctuation=True
        )
        popularity = track.get("popularity", 0)
        if (
            title_similarity > 0.70
            and artist_similarity > 0.62
            and popularity > best_popularity
        ):
            best_track = track
            best_popularity = popularity
    return best_track


def _choose_top_hit_result(source: Track, results: list[Track]) -> Track | None:
    selected_track = None
    selected_title_similarity = 0.0
    selected_artist_similarity = 0.0

    for track in results:
        title_similarity, artist_similarity = track_similarity(
            source, track, strip_punctuation=True
        )
        if track.get("top_hit") is True:
            selected_track = track
            selected_title_similarity = title_similarity
            selected_artist_similarity = artist_similarity
        elif (
            artist_similarity > 0.6
            and title_similarity > 0.72
            and artist_similarity > selected_artist_similarity
            and title_similarity > selected_title_similarity
        ):
            selected_track = track
            selected_title_similarity = title_similarity
            selected_artist_similarity = artist_similarity
    return selected_track


def _choose_closest_result(source: Track, results: list[Track]) -> Track | None:
    best_track = None
    best_score = (0.0, 0.0)
    for track in results:
        score = track_similarity(source, track, strip_punctuation=True)
        if score[0] > 0.72 and score[1] > 0.6 and score > best_score:
            best_track = track
            best_score = score
    return best_track
