from pathlib import Path

import pytest

from packages import runner

INPUTS = {
    "source": "pass",
    "train": b"train",
    "test": b"test",
    "sample_submission": b"sample",
}
IMAGE = "sha256:" + "a" * 64


@pytest.mark.parametrize(
    "options",
    [
        {"time_limit_seconds": 61},
        {"memory_limit_mb": 2049},
        {"cpu_limit": 3},
        {"time_limit_seconds": 0},
        {"cpu_limit": True},
        {"mode": "ADMIN"},
    ],
)
def test_limits_fail_closed(options, monkeypatch):
    monkeypatch.setattr(
        runner, "_docker", lambda *args: pytest.fail("unexpected Docker call")
    )
    with pytest.raises(ValueError):
        runner.run(**INPUTS, **options)


@pytest.mark.parametrize("failure", ["run", "exec"])
def test_cleanup_on_failure(monkeypatch, failure):
    calls = []
    roots = []

    def docker(*args):
        calls.append(args)
        if args[0] == "image":
            return IMAGE
        if args[0] == "run":
            assert args[-1] == IMAGE
            assert "--network=none" in args
            mount = args[args.index("--mount") + 1]
            root = Path(mount.split("src=")[1].split(",")[0])
            roots.append(root)
            assert sorted(p.name for p in root.rglob("*") if p.is_file()) == [
                "sample_submission.csv",
                "solution.py",
                "test.csv",
                "train.csv",
            ]
            if failure == "run":
                raise runner.RunnerError("start failed")

    def fail(*args):
        raise runner.RunnerError("exec failed")

    monkeypatch.setattr(runner, "_docker", docker)
    monkeypatch.setattr(runner, "_exec", fail)
    with pytest.raises(runner.RunnerError):
        runner.run(**INPUTS)
    assert calls[-1] == ("rm", "-f", calls[1][calls[1].index("--name") + 1])
    assert not roots[0].exists()


def test_invalid_bytes_stay_bounded(monkeypatch):
    monkeypatch.setattr(
        runner, "_exec", lambda *args: (1, b"\xff" * runner.LOG_LIMIT, b"", False)
    )
    monkeypatch.setattr(runner, "_docker", lambda *args: "false")
    result = runner._execute("fixture", IMAGE, 60, "RUN")
    assert result.truncated
    assert len(result.stdout.encode()) <= runner.LOG_LIMIT
