# Planned execution boundary

Local trusted operator only. Host access exposes labels. Docker isolation requires further review before public use.

Only the worker controls Docker. Start a fresh non-root container without network, privileges, capabilities, secrets, socket or host tree. Keep default seccomp, disable privilege escalation and use read-only root and inputs. Copy only solution.py and public CSVs. Bound writable scratch and output. Limit CPU to 2, memory to 2 GiB without extra swap, processes to 128 and wall time to 60 seconds. Enforce a host deadline and remove containers and temporary files even on failure.

Cap combined logs at 256 KiB. Extract only a regular output/predictions.csv up to 10 MiB. Reject links and paths outside output. Never deserialize executable artifacts. Private labels remain in trusted storage outside web roots. Return aggregate metrics only.
