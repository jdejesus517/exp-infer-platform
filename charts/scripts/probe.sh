#!/usr/bin/env bash
# Send POST /predict to the inference API every 50 ms until a stop file
# appears, then report how many requests succeeded and failed. Exits non-zero
# if any request failed, or if none were sent.
#
# Run it in the background around a disruptive change (rollout, drain, pod
# deletion) to check the API keeps answering:
#
#   charts/scripts/probe.sh /tmp/probe.stop & probe=$!
#   helm upgrade ...
#   touch /tmp/probe.stop; wait "$probe"
#
# Usage: probe.sh <stop-file> [base-url]   (base-url defaults to http://localhost:8000)
set -uo pipefail

stop_file=${1:?usage: probe.sh <stop-file> [base-url]}
base_url=${2:-http://localhost:8000}
expected='{"response":"probe"}'
ok=0
failed=0

rm -f "$stop_file"
while [[ ! -e "$stop_file" ]]; do
  started=$(date +%s%N)
  output=$(curl -s -m 2 -w '\n%{http_code}' -X POST "$base_url/predict" \
    -H 'content-type: application/json' -d '{"prompt":"probe"}')
  code=${output##*$'\n'}
  body=${output%$'\n'*}
  elapsed_ms=$(( ($(date +%s%N) - started) / 1000000 ))
  if [[ "$code" == 200 && "$body" == "$expected" ]]; then
    ok=$((ok + 1))
  else
    failed=$((failed + 1))
    echo "$(date +%T.%3N) request failed: status=${code:-none} after ${elapsed_ms}ms" >&2
  fi
  sleep 0.05
done

echo "probe: ${ok} ok, ${failed} failed"
(( ok > 0 && failed == 0 ))
