"""Run in a separate isolated interpreter inside the sandbox."""

import os
import stat
import sys

LIMIT = 10 * 1024 * 1024

try:
    fd = os.open(
        "/work/output/predictions.csv", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    )
except FileNotFoundError:
    sys.exit(10)
except OSError:
    sys.exit(11)

info = os.fstat(fd)
if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
    sys.exit(11)
with os.fdopen(fd, "rb") as stream:
    data = stream.read(LIMIT + 1)
if len(data) != info.st_size:
    sys.exit(11)
sys.stdout.buffer.write(data)
