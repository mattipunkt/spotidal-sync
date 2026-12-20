import curses

from spotidal_sync.models import Playlist


def select_option_interactively(title: str, options: list[str]) -> str | None:
    if not options:
        raise ValueError("At least one option is required")
    return curses.wrapper(_option_selection_dialog, title, options)


def _option_selection_dialog(screen, title: str, options: list[str]) -> str | None:
    cursor = 0
    screen.keypad(True)

    while True:
        height, width = screen.getmaxyx()
        screen.erase()
        screen.addnstr(0, 0, title, max(1, width - 1))

        visible_rows = max(1, height - 2)
        first_visible = max(
            0, min(cursor - visible_rows + 1, len(options) - visible_rows)
        )
        for row, index in enumerate(
            range(first_visible, min(first_visible + visible_rows, len(options))),
            start=1,
        ):
            prefix = "> " if index == cursor else "  "
            screen.addnstr(row, 0, f"{prefix}{options[index]}", max(1, width - 1))
        screen.refresh()

        key = screen.getch()
        if key in (curses.KEY_UP, ord("k")):
            cursor = max(0, cursor - 1)
        elif key in (curses.KEY_DOWN, ord("j")):
            cursor = min(len(options) - 1, cursor + 1)
        elif key in (curses.KEY_ENTER, 10, 13):
            return options[cursor]
        elif key in (ord("q"), 27):
            return None


def select_playlists_interactively(playlists: list[Playlist]) -> list[Playlist]:
    if not playlists:
        print("No playlists available to select.")
        return []
    return curses.wrapper(_playlist_selection_dialog, playlists)


def _playlist_selection_dialog(screen, playlists: list[Playlist]) -> list[Playlist]:
    selected = [True] * len(playlists)
    cursor = 0
    screen.keypad(True)

    while True:
        height, width = screen.getmaxyx()
        screen.erase()
        screen.addnstr(
            0,
            0,
            "Choose playlists: arrows move, Space toggles, Enter syncs, "
            "a selects all, n selects none, q cancels",
            max(1, width - 1),
        )

        visible_rows = max(1, height - 2)
        first_visible = max(
            0, min(cursor - visible_rows + 1, len(playlists) - visible_rows)
        )
        for row, index in enumerate(
            range(first_visible, min(first_visible + visible_rows, len(playlists))),
            start=1,
        ):
            marker = "[x]" if selected[index] else "[ ]"
            prefix = "> " if index == cursor else "  "
            screen.addnstr(
                row,
                0,
                f"{prefix}{marker} {playlists[index]['name']}",
                max(1, width - 1),
            )
        screen.refresh()

        key = screen.getch()
        if key in (curses.KEY_UP, ord("k")):
            cursor = max(0, cursor - 1)
        elif key in (curses.KEY_DOWN, ord("j")):
            cursor = min(len(playlists) - 1, cursor + 1)
        elif key == ord(" "):
            selected[cursor] = not selected[cursor]
        elif key == ord("a"):
            selected = [True] * len(playlists)
        elif key == ord("n"):
            selected = [False] * len(playlists)
        elif key in (curses.KEY_ENTER, 10, 13):
            return [
                playlist
                for playlist, is_selected in zip(playlists, selected)
                if is_selected
            ]
        elif key in (ord("q"), 27):
            return []
