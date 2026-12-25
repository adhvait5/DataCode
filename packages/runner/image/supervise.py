"""Linux sandbox entry point for one solution. Never run on the host."""

import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

PR_SET_CHILD_SUBREAPER = 36


def drain_children():
    # Once the main script exits, orphans move here, even across sessions.
    # Killing a parent can expose another generation. Repeat until ECHILD.
    children = Path("/proc/thread-self/children")
    while True:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return
        if pid:
            continue
        for child in children.read_text().split():
            try:
                os.kill(int(child), signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.001)


if __name__ == "__main__":
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "Cannot supervise solution")
    result = subprocess.run([sys.executable, "-IBu", "/work/solution.py"], check=False)
    drain_children()
    sys.exit(0 if result.returncode == 0 else 1)
