from asyncio import Handle
from collections import namedtuple
from pathlib import Path

from libqtile import hook, qtile
from libqtile.config import ScratchPad
from libqtile.log_utils import logger
from PIL import Image

from groups import groups

bg_exists: bool = True
handles: list[Handle] = []
screen_group: dict[int, str] = {}

Resolution = tuple[int, int]
BackgroundMap = dict[Resolution, Path | str]
DelayedBackground = tuple[int, BackgroundMap]

qtile_wallpapers = Path().home() / "Pictures" / "qtile_wallpapers"
Background = namedtuple(
    "Background",
    ["dark", "light", "green", "red", "lock"],
)
background = Background(
    # primary resolution must be the first entry
    dark={
        (2560, 1440): qtile_wallpapers / "dark_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "dark_1680_1050.png",
    },
    light={
        (2560, 1440): qtile_wallpapers / "light_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "light_1680_1050.png",
    },
    green={
        (2560, 1440): qtile_wallpapers / "green_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "green_1680_1050.png",
    },
    red={
        (2560, 1440): qtile_wallpapers / "red_2560_1440.png",
        (1680, 1050): qtile_wallpapers / "red_1680_1050.png",
    },
    lock={
        (0, 0): qtile_wallpapers / "lock.png",
    },
)


def crop_img(img: Image.Image, width: int, height: int) -> Image.Image:
    crop_x = (img.size[0] - width) // 2
    crop_y = (img.size[1] - height) // 2

    box = (
        crop_x,
        crop_y,
        crop_x + width,
        crop_y + height,
    )

    return img.crop(box)


def _get_screens():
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


def make_i3lock_img(src_img_path, dst_img_path):
    with Image.open(src_img_path) as src_img:
        # if not (screens := qtile.get_screens()):
        screens = _get_screens()

        if len(screens) > 1:
            min_x = min(int(s["x"]) for s in screens)
            max_x = max(int(s["x"]) + int(s["width"]) for s in screens)
            min_y = min(int(s["y"]) for s in screens)
            max_y = max(int(s["y"]) + int(s["height"]) for s in screens)
            display_width = max_x - min_x
            display_height = max_y - min_y

            im = Image.new("RGBA", (display_width, display_height), "#010614")
            src_img = src_img.convert("RGBA")

            for scr in screens:
                scr_width = scr["width"]
                scr_height = scr["height"]
                tmp_img = crop_img(src_img, scr_width, scr_height)

                im.alpha_composite(
                    tmp_img, (scr["x"] - min_x, scr["y"] - min_y)
                )

        else:
            im = src_img
        im.save(dst_img_path)

    return str(dst_img_path)


def convert_img(src_img_path: Path | str, width: int, height: int) -> str:
    src_img_path = Path(src_img_path)
    stem = src_img_path.stem.rsplit("_", 2)[0]
    dst_img_str = src_img_path.with_stem(f"{stem}_{width}_{height}")

    with Image.open(src_img_path) as src_img:
        if src_img.size[0] == width and src_img.size[1] == height:
            im = src_img
        else:
            im = crop_img(src_img, width, height)

        im.save(dst_img_str)

    return str(dst_img_str)


def call_later_maybe(delay_pics: list[DelayedBackground]) -> None:
    if not bg_exists:
        return

    for handle in handles:
        handle.cancel()
    handles.clear()

    for d_pic in delay_pics:
        for scr in qtile.get_screens():
            screen = qtile.screens[scr["index"]]
            bg = d_pic[1].get(
                (scr["width"], scr["height"]), background.dark[(2560, 1440)]
            )

            if d_pic[0] == 0:
                screen.set_wallpaper(bg)
            else:
                handles.append(
                    qtile.call_later(d_pic[0], screen.set_wallpaper, bg)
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


def init_wallpaper() -> None:
    if bg_exists := qtile_wallpapers.exists():
        screens = _get_screens()
        for bg_type in background:
            if not bg_exists:
                break

            for scr in screens:
                width, height = scr["width"], scr["height"]
                for path in list(bg_type.values()):
                    if isinstance(path, Path) and path.exists():
                        with Image.open(str(path)) as img:
                            if img.size == (width, height):
                                bg_type[(width, height)] = str(path)

                    # Create lock screen image
                    elif bg_type is background.lock:
                        bg_type[(width, height)] = make_i3lock_img(
                            background.red[(2560, 1440)],
                            background.lock[(0, 0)],
                        )

                    # Check for wallpapers for the largest monitor
                    # other sizes can be created from them
                    elif (width, height) == (2560, 1440):
                        bg_exists = False
                        break

                    # Other sizes are created from main
                    else:
                        bg_type[(width, height)] = convert_img(
                            bg_type[(2560, 1440)], width, height
                        )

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
        hide_groups()
        call_later_maybe([(1, background.light), (3, background.green)])


@hook.subscribe.user("run_on_unlock")  # type: ignore
def wallpaper_on_unlock() -> None:
    if bg_exists:
        call_later_maybe([(1, background.light), (2, background.dark)])
        handles.append(qtile.call_later(4, unhide_groups))
