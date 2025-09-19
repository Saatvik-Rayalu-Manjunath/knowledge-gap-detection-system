#!/usr/bin/env bash
# tests/run_all.sh
# Full test runner for LivingKB (RunPod) — backend API + frontend E2E (Playwright-in-Docker).
set -euo pipefail

say(){ printf "\n\033[36m== %s ==\033[0m\n" "$*"; }
warn(){ printf "\033[33mWARN:\033[0m %s\n" "$*"; }
die(){ echo "ERROR: $*" >&2; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }

ROOT="${ROOT:-$PWD}"
[ -f "${ROOT}/docker-compose.yml" ] || die "Run from the project root (where docker-compose.yml lives)."

# --- Docker helper (reuses sudo if needed) ---
choose_docker(){
  local d="docker"
  if ! have docker; then die "Docker not found."; fi
  if docker info >/dev/null 2>&1; then echo "docker"; return; fi
  if have sudo && sudo docker info >/dev/null 2>&1; then echo "sudo docker"; return; fi
  die "Docker daemon not reachable."
}
DOCKER="$(choose_docker)"
COMPOSE="$DOCKER compose"

have curl || die "curl is required"
have jq   || die "jq is required"

NET="livingkb-runpod_default"          # from `name: livingkb-runpod` in compose
API="http://localhost:8000"
UI="http://localhost:8088"
APIZ="$UI/api"

# --- Helpers ---
wait_http_ok(){
  local url="$1"; local max="${2:-60}"; local t=0
  until curl -fsS "$url" >/dev/null 2>&1; do
    sleep 2; t=$((t+2))
    if [ "$t" -ge "$max" ]; then return 1; fi
  done
}

backup_env(){ [ -f .env ] && cp -f .env .env.test.bak || true; }
restore_env(){ [ -f .env.test.bak ] && mv -f .env.test.bak .env && echo "Restored original .env"; }
set_env(){
  [ -f .env ] || cp .env.sample .env
  sed -i 's/^GAP_THRESHOLD=.*/GAP_THRESHOLD=0.0/' .env
  sed -i 's/^RUNPOD_TIMEOUT_S=.*/RUNPOD_TIMEOUT_S=5/' .env
  sed -i 's/^RUNPOD_SYNC=.*/RUNPOD_SYNC=0/' .env
  # Clear RunPod creds to force offline/fallback paths
  sed -i 's/^RUNPOD_API_KEY=.*/RUNPOD_API_KEY=/' .env
  sed -i 's/^RUNPOD_ENDPOINT_ID=.*/RUNPOD_ENDPOINT_ID=/' .env
}

# --- Start stack with test env ---
say "Prepare test env"
pushd "$ROOT" >/dev/null
trap 'restore_env' EXIT
backup_env
set_env

say "Recreate API/worker/frontend with test env"
$COMPOSE up -d --force-recreate api worker frontend

say "Wait for API"
wait_http_ok "$API/healthz" 120 || { $COMPOSE logs --tail=200 api; die "API did not become healthy"; }

say "Wait for proxy"
wait_http_ok "$APIZ/healthz" 60 || { $COMPOSE logs --tail=200 frontend; warn "Frontend proxy not healthy yet."; }

# --- Backend tests ---
pass(){ printf "  \033[32m✔ %s\033[0m\n" "$*"; }
fail(){ printf "  \033[31m✘ %s\033[0m\n" "$*"; exit 1; }

say "Backend: seed KB"
KB1='{"title":"SAML SSO – Common Login Loop Causes","body":"NameID mismatch; ACS URL; clock skew.","product":"Identity","component":"SSO"}'
KB2='{"title":"SAML – Certificate Rotation (IdP & SP)","body":"Rotate IdP metadata and SP certificate; update trust.","product":"Identity","component":"SSO"}'
curl -fsS -X POST "$API/ingest" -H 'content-type: application/json' -d "$KB1" >/dev/null
curl -fsS -X POST "$API/ingest" -H 'content-type: application/json' -d "$KB2" >/dev/null
pass "Ingested two KB docs"

say "Backend: /recommendations (fallback path should work without RunPod)"
REQ='{"subject":"SAML loop with Okta","description":"NameID mismatch suspected","product":"Identity","component":"SSO"}'
ANS="$(curl -fsS -X POST "$API/recommendations" -H 'content-type: application/json' -d "$REQ")"
echo "$ANS" | jq -e '.answer_markdown | type=="string"' >/dev/null || fail "answer_markdown missing"
echo "$ANS" | jq -e '.top_articles | type=="array"' >/dev/null || fail "top_articles missing"
pass "Recommendations returned markdown + top_articles"

say "Backend: /radar exists and returns structure"
RAD="$(curl -fsS "$API/radar")"
echo "$RAD" | jq -e 'has("gaps") and has("stale")' >/dev/null || fail "/radar shape unexpected"
pass "Radar payload shape OK"

say "Backend: transcripts path (GAP_THRESHOLD=0.0 → always covered; no RunPod call)"
TX='{"transcripts":[{"title":"Okta NameID mismatch loop","body":"Looping at /login; NameID format mismatch","product":"Identity","component":"SSO"}]}'
TR="$(curl -fsS -X POST "$API/ingest/transcripts" -H 'content-type: application/json' -d "$TX")"
echo "$TR" | jq -e '.[0].status=="covered"' >/dev/null || fail "Transcript not covered (would require RunPod); check GAP_THRESHOLD"
pass "Transcripts handled with covered status"

say "Backend: drafts list (should be empty or only prior runs)"
DL="$(curl -fsS "$API/drafts/list")"
echo "$DL" | jq -e '.drafts | type=="array"' >/dev/null || fail "Drafts list missing"
pass "Drafts endpoint OK"

# --- Frontend E2E via Playwright in Docker ---
say "Frontend E2E (Playwright-in-Docker)"
$DOCKER pull mcr.microsoft.com/playwright:v1.47.2-jammy >/dev/null

# run tests from tests/ui/e2e.spec.ts against the stack network
$DOCKER run --rm \
  --network "$NET" \
  -e BASE_URL="${UI}" \
  -v "$PWD/tests/ui:/tests/ui:ro" \
  mcr.microsoft.com/playwright:v1.47.2-jammy \
  bash -lc 'set -e; cd /tests/ui; \
    npm init -y >/dev/null 2>&1; \
    npm i -D @playwright/test@1.47.2 >/dev/null 2>&1; \
    npx playwright test e2e.spec.ts --reporter=list'

pass "Frontend E2E passed"

say "All tests passed ✅"
echo
echo "Tip: restore original env (already auto on exit) and restart:"
echo "  $COMPOSE up -d --force-recreate api worker frontend"
popd >/dev/null

