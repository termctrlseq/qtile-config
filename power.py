from pathlib import Path

from libqtile.lazy import lazy
from qtile_extras.popup import PopupImage, PopupRelativeLayout, PopupText

from globals_config import Color

qdir = Path(__file__).parent
icons = Path().home() / "Pictures" / "icons"


def show_power_menu(qtile):

    controls = [
        PopupImage(
            filename=str(icons / "lock-alt-svgrepo-com.svg"),
            pos_x=0.1,
            pos_y=0.25,
            width=0.1,
            height=0.5,
            mouse_callbacks={
                "Button1": lazy.spawn(str(qdir / "i3lock_wrapper.sh"))
            },
            highlight=Color.PINK,
            highlight_method="mask",
            colour=Color.DARK_BLUE_GRAY,
            mask=True,
        ),
        PopupImage(
            filename=str(icons / "sleep-svgrepo-com-02.svg"),
            pos_x=0.33,
            pos_y=0.25,
            width=0.1,
            height=0.5,
            mouse_callbacks={"Button1": lazy.spawn(str(qdir / "suspend.sh"))},
            highlight=Color.BLUE,
            highlight_method="mask",
            colour=Color.DARK_BLUE_GRAY,
            mask=True,
        ),
        PopupImage(
            filename=str(icons / "restart-square-svgrepo-com.svg"),
            pos_x=0.57,
            pos_y=0.25,
            width=0.1,
            height=0.5,
            mouse_callbacks={"Button1": lazy.restart()},
            highlight=Color.YELLOW,
            highlight_method="mask",
            colour=Color.DARK_BLUE_GRAY,
            mask=True,
        ),
        PopupImage(
            filename=str(icons / "power-svgrepo-com.svg"),
            pos_x=0.8,
            pos_y=0.25,
            width=0.1,
            height=0.5,
            mouse_callbacks={"Button1": lazy.shutdown()},
            highlight=Color.RED,
            highlight_method="mask",
            colour=Color.DARK_BLUE_GRAY,
            mask=True,
        ),
    ]

    layout = PopupRelativeLayout(
        qtile,
        width=1000,
        height=200,
        controls=controls,
        initial_focus=None,
        background=f"{Color.GRAY_VIOLET}cc",
        border=Color.BLUE,
        border_width=3,
    )

    layout.show(centered=True)
