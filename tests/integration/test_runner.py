"""Opt-in Docker tests using trusted fixtures in place of the Phase 5 worker."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from packages.evaluator import evaluate
from packages.runner import LOG_LIMIT, run
from scripts.generate_datasets import generate

pytestmark = pytest.mark.skipif(
    os.environ.get("DATACODE_TEST_RUNNER") != "1",
    reason="Run make test-runner with Docker Desktop",
)


def containers():
    return set(
        subprocess.check_output(
            ["docker", "ps", "-aq", "--filter", "name=datacode-run-"], text=True
        ).splitlines()
    )


@pytest.fixture(autouse=True)
def cleanup():
    before = containers()
    yield
    assert containers() <= before


def execute(source, **options):
    return run(
        source=source,
        train=b"x,y",
        test=b"x",
        sample_submission=b"x,prediction",
        **options,
    )


def test_limits():
    result = execute(
        """
import errno, os, socket
from pathlib import Path
assert os.getuid() == 65532
assert set(os.listdir("data")) == {"train.csv", "test.csv", "sample_submission.csv"}
assert set(os.listdir()) == {"solution.py","data","output"}
assert not Path("/var/run/docker.sock").exists()
assert "DJANGO_SECRET_KEY" not in os.environ
status = Path("/proc/self/status").read_text()
assert "NoNewPrivs:\\t1" in status and "Seccomp:\\t2" in status
assert "CapEff:\\t0000000000000000" in status
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    assert sock.connect_ex(("192.0.2.1", 80)) == errno.ENETUNREACH
for path in ["/work","/","/work/data"]:
    assert os.statvfs(path).f_flag & os.ST_RDONLY
for path, size in [("/tmp",64),("output",16)]:
    info = os.statvfs(path)
    assert info.f_blocks * info.f_frsize <= size*1024**2
cg = Path("/sys/fs/cgroup")
assert int((cg/"pids.max").read_text()) == 128
assert int((cg/"memory.max").read_text()) == 2048*1024**2
assert int((cg/"memory.swap.max").read_text()) == 0
quota, period = map(int,(cg/"cpu.max").read_text().split())
assert quota == period*2
print("ok")
""",
        mode="RUN",
    )
    assert result.status == "COMPLETED", result.stderr
    assert result.stdout.strip() == "ok"
    assert result.predictions is None


@pytest.mark.parametrize(
    "folder,id_column,target",
    [
        ("classification/customer-churn", "customer_id", "churn"),
        ("regression/house-price-prediction", "property_id", "sale_price"),
    ],
)
def test_benchmarks(tmp_path, folder, id_column, target):
    revision = shutil.copytree(
        Path(__file__).parents[2] / "problem_bank" / folder / "v1", tmp_path / "v1"
    )
    generate(revision)
    config = json.loads((revision / "problem.yaml").read_text())["evaluation"]
    for kind in ("baseline", "reference"):
        result = run(
            source=(revision / f"{kind}.py").read_text(),
            train=(revision / "train.csv").read_bytes(),
            test=(revision / "test.csv").read_bytes(),
            sample_submission=(revision / "sample_submission.csv").read_bytes(),
        )
        assert result.status == "COMPLETED", result.stderr
        grade = evaluate(
            result.predictions,
            (revision / "labels.csv").read_bytes(),
            id_column=id_column,
            target_column=target,
            metric=config["metric"],
            acceptance_threshold=config["acceptance_threshold"],
        )
        print(folder, kind, grade.metric, grade.score)
        assert grade.verdict == (
            "ACCEPTED" if kind == "reference" else "BELOW_THRESHOLD"
        )


@pytest.mark.parametrize(
    "source",
    [
        "pass",
        "import os; os.symlink('/etc/passwd','output/predictions.csv')",
        "import os; os.mkfifo('output/predictions.csv')",
        "open('output/predictions.csv','wb').truncate(10485761)",
        "import os; open('output/file','w').close(); os.link('output/file','output/predictions.csv')",
    ],
)
def test_invalid(source):
    result = execute(source)
    assert result.status == "INVALID_PREDICTIONS"
    assert result.predictions is None


def test_deadline():
    assert (
        execute("import time; time.sleep(10)", time_limit_seconds=1).status
        == "TIME_LIMIT_EXCEEDED"
    )


def test_logs():
    result = execute(
        "import sys; print('x'*300000); print('y'*300000,file=sys.stderr); raise ValueError"
    )
    assert result.status == "RUNTIME_ERROR"
    assert result.truncated
    assert len(result.stdout.encode()) + len(result.stderr.encode()) == LOG_LIMIT


def test_memory():
    result = execute("x = bytearray(160 * 1024**2)", memory_limit_mb=64)
    assert result.status == "MEMORY_LIMIT_EXCEEDED", result.stderr


@pytest.mark.parametrize("exhaust", [False, True])
def test_reap_before_collection(exhaust):
    # Keep inherited log pipes open in one case. In the other, leave no
    # process slots for a new collector until the supervisor drains children.
    source = f"""
import os
import time
from pathlib import Path

Path("output/predictions.csv").write_bytes(b"x,prediction\\n1,0\\n")
while True:
    try:
        child = os.fork()
    except BlockingIOError:
        print("limit reached")
        break
    if child == 0:
        os.setsid()
        if {exhaust}:
            os.close(1)
            os.close(2)
        time.sleep(30)
        os._exit(0)
    if not {exhaust}:
        break
"""
    result = execute(source, time_limit_seconds=5)
    assert result.status == "COMPLETED", result.stderr
    assert result.predictions == b"x,prediction\n1,0\n"
    if exhaust:
        assert "limit reached" in result.stdout
