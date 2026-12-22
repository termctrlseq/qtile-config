from asyncio import Handle
from collections import namedtuple
from pathlib import Path

from libqtile import hook, qtile
from libqtile.config import ScratchPad
from PIL import Image

from groups import groups

bg_exists: bool = True
handles: list[Handle] = []
screen_group: dict[int, str] = {}

Resolution = tuple[int, int]
BackgroundMap = dict[Resolution, Path | str]
DelayedBackground = tuple[int, BackgroundMap]
ScreenLayout = tuple[tuple[int, int, int, int], ...]

PRIMARY_RESOLUTION: Resolution = (2560, 1440)

qtile_wallpapers = Path.home() / "Pictures" / "qtile_wallpapers"

Background = namedtuple(
    "Background",
    ["dark", "light", "green", "red", "lock"],
)

background = Background(
    # Primary resolution must be the first entry.
    dark={
        PRIMARY_RESOLUTION: qtile_wallpapers / "dark_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "dark_1680_1050.png",
    },
    light={
        PRIMARY_RESOLUTION: qtile_wallpapers / "light_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "light_1680_1050.png",
    },
    green={
        PRIMARY_RESOLUTION: qtile_wallpapers / "green_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "green_1680_1050.png",
    },
    red={
        PRIMARY_RESOLUTION: qtile_wallpapers / "red_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "red_1680_1050.png",
    },
    lock={},
)

LOCK_IMAGE = qtile_wallpapers / "lock.png"


def crop_img(img: Image.Image, width: int, height: int) -> Image.Image:
    crop_x = (img.width - width) // 2
    crop_y = (img.height - height) // 2

    box = (
        crop_x,
        crop_y,
        crop_x + width,
        crop_y + height,
    )

    return img.crop(box)


def _get_screens():
    """Return the saved screen layout used to prepare wallpaper assets."""
    screens = [
        {
            "gaps": {
                "bottom": None,
                "left": None,
                "right": None,
                "top": (0, 0, 2556, 25),
            },
            "group": "1",
            "height": 1440,
            "index": 0,
            "width": 2560,
            "x": 0,
            "y": 0,
        },
        {
            "gaps": {
                "bottom": None,
                "left": None,
                "right": None,
                "top": (2560, 0, 1676, 25),
            },
            "group": "2",
            "height": 1050,
            "index": 1,
            "width": 1680,
            "x": 2560,
            "y": 0,
        },
    ]

    return screens.copy()


def get_screen_layout(screens: list[dict]) -> ScreenLayout:
    return tuple(
        sorted(
            (
                scr["x"],
                scr["y"],
                scr["width"],
                scr["height"],
            )
            for scr in screens
        )
    )


def get_lock_img_path(layout: ScreenLayout) -> Path:
    layout_name = "_".join(
        f"{width}x{height}{x:+d}{y:+d}" for x, y, width, height in layout
    )

    return qtile_wallpapers / f"lock_{layout_name}.png"


def make_i3lock_img(
    src_img_path: Path | str,
    dst_img_path: Path | str,
    screens: list[dict],
) -> str:
    with Image.open(src_img_path) as src_img:
        if len(screens) > 1:
            min_x = min(scr["x"] for scr in screens)
            max_x = max(scr["x"] + scr["width"] for scr in screens)
            min_y = min(scr["y"] for scr in screens)
            max_y = max(scr["y"] + scr["height"] for scr in screens)

            display_width = max_x - min_x
            display_height = max_y - min_y

            im = Image.new(
                "RGBA",
                (display_width, display_height),
                "#010614",
            )
            src_img = src_img.convert("RGBA")

            for scr in screens:
                tmp_img = crop_img(
                    src_img,
                    scr["width"],
                    scr["height"],
                )

                im.alpha_composite(
                    tmp_img,
                    (scr["x"] - min_x, scr["y"] - min_y),
                )
        else:
            im = src_img

        im.save(dst_img_path)

    return str(dst_img_path)


def convert_img(
    src_img_path: Path | str,
    width: int,
    height: int,
) -> str:
    src_img_path = Path(src_img_path)
    stem = src_img_path.stem.rsplit("_", 2)[0]
    dst_img_path = src_img_path.with_stem(f"{stem}_{width}_{height}")

    with Image.open(src_img_path) as src_img:
        if src_img.size == (width, height):
            im = src_img
        else:
            im = crop_img(src_img, width, height)

        im.save(dst_img_path)

    return str(dst_img_path)


def call_later_maybe(delay_pics: list[DelayedBackground]) -> None:
    if not bg_exists:
        return

    for handle in handles:
        handle.cancel()
    handles.clear()

    for delay, bg_map in delay_pics:
        for scr in qtile.get_screens():
            screen = qtile.screens[scr["index"]]
            bg = bg_map.get(
                (scr["width"], scr["height"]),
                background.dark[PRIMARY_RESOLUTION],
            )

            if delay == 0:
                screen.set_wallpaper(bg)
            else:
                handles.append(
                    qtile.call_later(delay, screen.set_wallpaper, bg)
                )


def hide_groups() -> None:
    current_screen = qtile.current_screen.info().get("index", 0)

    for k, v in qtile.get_groups().items():
        if v["screen"] is not None and len(k) < 3:
            screen_group[v["screen"]] = k
            qtile.to_screen(v["screen"])
            qtile.groups_map[f"10{k}"].toscreen()

    qtile.to_screen(current_screen)


def unhide_groups() -> None:
    current_screen = qtile.current_screen.info().get("index", 0)

    for k, v in reversed(screen_group.items()):
        qtile.to_screen(k)
        qtile.groups_map[v].toscreen()

    screen_group.clear()
    qtile.to_screen(current_screen)


def get_lock_image(screens):
    layout = get_screen_layout(screens)
    lock_img = get_lock_img_path(layout)

    if not lock_img.is_file():
        make_i3lock_img(
            background.red[PRIMARY_RESOLUTION],
            lock_img,
            screens,
        )

    return str(lock_img)


def init_wallpaper() -> None:
    global bg_exists

    if not qtile_wallpapers.is_dir():
        bg_exists = False
        return

    screens = _get_screens()
    wallpaper_maps = (
        background.dark,
        background.light,
        background.green,
        background.red,
    )

    for bg_map in wallpaper_maps:
        primary_img = Path(bg_map[PRIMARY_RESOLUTION])

        if not primary_img.is_file():
            bg_exists = False
            break

        with Image.open(primary_img) as img:
            if img.size != PRIMARY_RESOLUTION:
                bg_exists = False
                break

        bg_map[PRIMARY_RESOLUTION] = str(primary_img)

        for scr in screens:
            resolution = (scr["width"], scr["height"])

            if resolution == PRIMARY_RESOLUTION:
                continue

            img_path = bg_map.get(resolution)

            if img_path is not None and Path(img_path).is_file():
                with Image.open(img_path) as img:
                    if img.size == resolution:
                        bg_map[resolution] = str(img_path)
                        continue

            bg_map[resolution] = convert_img(
                primary_img,
                *resolution,
            )

    if bg_exists:
        layout = get_screen_layout(screens)
        background.lock[layout] = get_lock_image(screens)

    for i in range(5):
        groups.append(ScratchPad(f"10{i + 1}"))


init_wallpaper()


@hook.subscribe.startup
def wallpaper_on_startup() -> None:
    if bg_exists:
        call_later_maybe([(0, background.light), (3, background.dark)])


@hook.subscribe.user("run_on_lock")  # type: ignore
def wallpaper_on_lock() -> None:
    if bg_exists:
        screens = qtile.get_screens()
        layout = get_screen_layout(screens)
        lock_cur = Path(LOCK_IMAGE)
        lock_image = background.lock.get(layout)
        if lock_image is None or not Path(lock_image).is_file():
            lock_image = background.lock[layout] = get_lock_image(screens)
        lock_new = Path(lock_image)

        if lock_cur.resolve() != lock_new.resolve():
            tmp = lock_cur.with_suffix(".tmp")
            tmp.unlink(missing_ok=True)
            tmp.symlink_to(lock_new)
            tmp.replace(lock_cur)

        hide_groups()
        call_later_maybe([(1, background.light), (3, background.green)])


@hook.subscribe.user("run_on_unlock")  # type: ignore
def wallpaper_on_unlock() -> None:
    if bg_exists:
        call_later_maybe([(1, background.light), (2, background.dark)])
        handles.append(qtile.call_later(4, unhide_groups))
