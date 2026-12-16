# Sourced through BASH_ENV by every bash a DAILY sweep starts (src/sweep.py,
# tools/sweep_region.sh; 16 December 2026). It wraps python3 so the steps of
# config/sweep-weekly-only.txt (rosters, profiles, courts, petitions,
# editions, briefs...) are skipped, saying so, and every other command runs
# as written. Nothing changes unless SWEEP_MODE=daily.
if [ "${SWEEP_MODE:-}" = daily ] && [ -z "${_SWEEP_ENV_LOADED:-}" ]; then
  _SWEEP_ENV_LOADED=1
  _SWEEP_ONLY_FILE="${SWEEP_WEEKLY_ONLY:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/config/sweep-weekly-only.txt}"
  _SWEEP_PATTERNS=()
  if [ -f "$_SWEEP_ONLY_FILE" ]; then
    while IFS= read -r _l || [ -n "$_l" ]; do
      _l="${_l%%#*}"; _l="${_l//[[:space:]]/}"
      [ -n "$_l" ] && _SWEEP_PATTERNS+=("$_l")
    done < "$_SWEEP_ONLY_FILE"
  fi
  python3() {
    local first="${1:-}" name p
    case "$first" in
      tools/*.py|*/tools/*.py)
        name="${first##*/}"; name="${name%.py}"
        for p in "${_SWEEP_PATTERNS[@]}"; do
          # shellcheck disable=SC2053
          if [[ "$name" == $p ]]; then
            echo "  [sweep] daily run: $name runs in the weekly only"
            return 0
          fi
        done ;;
    esac
    command python3 "$@"
  }
  export -f python3 2>/dev/null || true
fi
