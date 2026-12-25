# Local execution boundary

Local trusted operator only. Host access exposes labels. Docker isolation requires further review before public use.

Only the worker controls Docker. Start a fresh non-root container without network, privileges, capabilities, secrets, socket or host tree. Keep default seccomp, disable privilege escalation and use read-only root and inputs. Copy only solution.py and public CSVs. Bound writable scratch and output. Limit CPU to 2, memory to 2 GiB without extra swap, processes to 128 and wall time to 60 seconds. Enforce a host deadline and remove containers and temporary files even on failure.

Cap combined logs at 256 KiB. Extract only a regular output/predictions.csv up to 10 MiB. Reject links and paths outside output. Never deserialize executable artifacts. Private labels remain in trusted storage outside web roots. Return aggregate metrics only.

## Phase 4 worker contract

Build locally with `make runner-image` on Docker Desktop for Apple Silicon. The build context allowlists only the collector and hashed wheel requirements. The base image is pinned by digest. To refresh dependencies, edit requirements.in, run the uv command in requirements.txt from the repository root, review the diff, rebuild and repeat the Docker tests. Trust only an operator-controlled local Docker daemon with default seccomp and cgroup limits enabled. Each invocation resolves the local tag to an immutable image ID and disables pulls.

The future worker calls `packages.runner.run(source=source, train=train_bytes, test=test_bytes, sample_submission=sample_bytes, mode="SUBMIT")`. Supply verified public CSV bytes and one Python source string. Optional integer time_limit_seconds, memory_limit_mb and cpu_limit may reduce the defaults (60, 2048, 2). The worker must keep the private label file outside this interface. Run a benchmark as the sole script in a separate sandbox.

The runner stages a read-only directory inside a private temporary directory. Output is a separate 16 MiB tmpfs, scratch is 64 MiB and shared memory is 16 MiB. A separate isolated Python process opens the fixed output path without following links, checks the descriptor and streams bounded bytes. All returned bytes remain untrusted. No archives are extracted on the host. Both execution and collection share a monotonic deadline. Container setup and removal have independent Docker CLI timeouts. A 90-second idle process limits container lifetime if the worker dies. Forced worker termination or daemon failure can leave stopped containers or temporary files requiring operator cleanup.

Execution includes status, runtime_image_digest (local image ID), execution_time_ms, stdout, stderr, truncated and optional predictions bytes. COMPLETED means execution succeeded. RUN permits missing predictions. SUBMIT requires the file and still needs Phase 3 CSV validation and grading. Other outcomes include INVALID_PREDICTIONS, RUNTIME_ERROR, TIME_LIMIT_EXCEEDED and MEMORY_LIMIT_EXCEEDED when Docker reports an OOM kill. Keep RunnerError and infrastructure diagnostics internal. Phase 5 owns persistence, queue recovery and candidate responses.
