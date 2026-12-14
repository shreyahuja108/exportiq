#!/usr/bin/env bash
# Include new project files that have not yet been staged. Never print matches.
set -euo pipefail
cd "$(dirname "$0")/.."
git ls-files --cached --others --exclude-standard -z |
    xargs -0 detect-secrets scan --all-files --no-verify |
    python3 -c 'import json,sys
findings=json.load(sys.stdin)["results"]
for path,items in findings.items():
    for item in items:
        print(path,item["line_number"],item["type"])
print("Secret scan findings",sum(map(len,findings.values())))
sys.exit(bool(findings))'
