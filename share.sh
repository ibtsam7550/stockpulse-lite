#!/bin/bash
# Temporary public https link (works from any network while this runs)
cd "$(dirname "$0")"
[ -x cloudflared ] || { curl -L -o cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 && chmod +x cloudflared; }
./run.sh & trap "kill $!" EXIT
until curl -sf localhost:8000/api/meta >/dev/null; do sleep 2; done
./cloudflared tunnel --url http://localhost:8000
