#!/bin/sh
failed=0
for tool in node pnpm uv docker; do
  "$tool" --version || failed=1
done
node -e 'if(process.versions.node.split(".")[0]!=="22") process.exit(1)' || { echo "Use Node 22"; failed=1; }
docker compose version && docker info >/dev/null || { echo "Install and start Docker with Compose v2"; failed=1; }
exit "$failed"
