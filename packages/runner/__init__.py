"""Worker-only Docker boundary. No Django, storage paths or private inputs."""

import os
import re
import selectors
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "datacode-runner:phase4"
LOG_LIMIT = 256 * 1024
OUTPUT_LIMIT = 10 * 1024 * 1024


class RunnerError(RuntimeError):
    """Infrastructure failure. Do not expose Docker diagnostics to candidates."""


@dataclass(frozen=True)
class Execution:
    status: str
    runtime_image_digest: str
    execution_time_ms: int
    stdout: str
    stderr: str
    truncated: bool
    predictions: bytes | None = None


def _docker(*args):
    try:
        return (
            subprocess.run(
                ["docker", *args], check=True, capture_output=True, timeout=15
            )
            .stdout.decode()
            .strip()
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RunnerError(f"Docker {args[0]} failed") from exc


def _start(name, image, root, cpu, memory):
    _docker(
        "run",
        "--detach",
        "--pull=never",
        "--platform=linux/arm64",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user=65532:65532",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--log-driver=none",
        "--pids-limit=128",
        "--ulimit=nofile=256:256",
        "--ulimit=core=0:0",
        f"--cpus={cpu}",
        f"--memory={memory}m",
        f"--memory-swap={memory}m",
        "--shm-size=16m",
        "--mount",
        f"type=bind,src={root},dst=/work,readonly",
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,noexec,size=64m,mode=1777",
        "--tmpfs",
        "/work/output:rw,nosuid,nodev,noexec,size=16m,uid=65532,gid=65532,mode=0700",
        image,
    )


def _exec(name, script, limit, deadline):
    """Drain both pipes concurrently, retaining at most limit bytes combined."""
    buffers = [bytearray(), bytearray()]
    remaining = limit
    truncated = False
    command = ["docker", "exec", name, "python", "-IBu"]
    if script == "/collect.py":
        command.append("-S")
    with (
        subprocess.Popen(
            [*command, script],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as process,
        selectors.DefaultSelector() as pipes,
    ):
        try:
            for stream, buffer in zip((process.stdout, process.stderr), buffers):
                pipes.register(stream, selectors.EVENT_READ, buffer)
            while pipes.get_map():
                wait = deadline - time.monotonic()
                if wait <= 0 or not (events := pipes.select(wait)):
                    raise TimeoutError
                for key, _ in events:
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        pipes.unregister(key.fileobj)
                        continue
                    truncated |= len(chunk) > remaining
                    kept = chunk[:remaining]
                    key.data.extend(kept)
                    remaining -= len(kept)
            try:
                code = process.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                raise TimeoutError from None
            return code, bytes(buffers[0]), bytes(buffers[1]), truncated
        finally:
            if process.poll() is None:
                process.kill()


def _execute(name, image, seconds, mode):
    start = time.monotonic()
    deadline = start + seconds
    out = err = b""
    truncated = False
    predictions = None
    try:
        code, out, err, truncated = _exec(name, "solution.py", LOG_LIMIT, deadline)
        status = "RUNTIME_ERROR" if code else "COMPLETED"
        if not code:
            result, data, diagnostics, overflow = _exec(
                name, "/collect.py", OUTPUT_LIMIT, deadline
            )
            if result == 10 and mode == "RUN":
                pass
            elif result in (10, 11) or overflow:
                status = "INVALID_PREDICTIONS"
            elif result or diagnostics:
                raise RunnerError("Output collection failed")
            else:
                predictions = data
    except TimeoutError:
        status = "TIME_LIMIT_EXCEEDED"
    elapsed = int((time.monotonic() - start) * 1000)
    if (
        status == "RUNTIME_ERROR"
        and _docker("inspect", "-f", "{{.State.OOMKilled}}", name) == "true"
    ):
        status = "MEMORY_LIMIT_EXCEEDED"
    # Invalid UTF-8 can expand into multi-byte replacement characters.
    logs = []
    remaining = LOG_LIMIT
    for raw in (out, err):
        encoded = raw.decode(errors="replace").replace("\0", "").encode()
        truncated |= len(encoded) > remaining
        logs.append(encoded[:remaining].decode(errors="ignore"))
        remaining -= min(remaining, len(encoded))
    return Execution(
        status,
        image,
        elapsed,
        logs[0],
        logs[1],
        truncated,
        predictions,
    )


def run(
    *,
    source: str,
    train: bytes,
    test: bytes,
    sample_submission: bytes,
    mode="SUBMIT",
    time_limit_seconds=60,
    memory_limit_mb=2048,
    cpu_limit=2,
) -> Execution:
    """Stage only public bytes and one script in a fresh read-only workspace."""
    limits = [(time_limit_seconds, 60), (memory_limit_mb, 2048), (cpu_limit, 2)]
    if mode not in ("RUN", "SUBMIT") or any(
        type(n) is not int or not 0 < n <= cap for n, cap in limits
    ):
        raise ValueError("Invalid execution mode or limits")
    image = _docker("image", "inspect", "-f", "{{.Id}}", IMAGE)
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise RunnerError("Invalid image ID")
    name = f"datacode-run-{uuid.uuid4().hex}"
    with tempfile.TemporaryDirectory() as path:
        root = Path(path).resolve() / "work"
        root.mkdir()
        (root / "data").mkdir()
        (root / "output").mkdir()
        for filename, content in {
            "solution.py": source.encode(),
            "data/train.csv": train,
            "data/test.csv": test,
            "data/sample_submission.csv": sample_submission,
        }.items():
            file = root / filename
            file.write_bytes(content)
            file.chmod(0o444)
        for directory in (root / "data", root / "output", root):
            directory.chmod(0o755)
        try:
            _start(name, image, root, cpu_limit, memory_limit_mb)
            return _execute(name, image, time_limit_seconds, mode)
        finally:
            _docker("rm", "-f", name)
