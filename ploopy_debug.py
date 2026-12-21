import signal
import time
from datetime import datetime as dt
from os import pidfd_open
from pathlib import Path

from libqtile.config import Key
from libqtile.lazy import lazy
from libqtile.log_utils import logger

from globals_config import SUPER


def start_logging(_qtile):
    ploopy_log = "/home/anton/.config/ploopy/ploopy.log"
    PID_FILE = Path("/run/user/1000/ploopy.pid")

    pid = int(PID_FILE.read_text().strip())
    pidfd = pidfd_open(pid)
    signal.pidfd_send_signal(pidfd, signal.SIGUSR2)
    now = dt.now().strftime("%H:%M:%S.%f")
    tmono = time.monotonic()
    logger.warning(
        "Ploopy start logging signal sent at: now=%s, monotonic=%s",
        now,
        tmono,
    )


_dump_log_key = Key(
    [SUPER],
    "u",
    lazy.function(start_logging),
    desc="Signal ploopy to dump log",
)
