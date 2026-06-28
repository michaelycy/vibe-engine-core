#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=./_local_common.sh
source "${SCRIPT_DIR}/_local_common.sh"

activate_venv

cd "${REPO_ROOT}"
exec python -m unittest discover -s tests -v
