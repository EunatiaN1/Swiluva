#!/usr/bin/env bash
# Oracle Cloud Always Free idle-reclaim prevention:
# Runs a brief ~25-second bounded CPU workload every 4 hours so 7-day 95th percentile CPU stays above Oracle's 10% reclamation threshold.
set -euo pipefail
python3 -c "
import hashlib, time
end = time.time() + 25
h = b'swiluva-keepalive'
while time.time() < end:
    h = hashlib.sha256(h).digest()
print('Swiluva Oracle ARM idle-prevention burst complete')
"
