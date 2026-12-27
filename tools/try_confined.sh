#!/bin/bash
# The add-on as Home Assistant OS runs it: its image, under its AppArmor profile, which is enforced.
# Needs Docker, a kernel with AppArmor, and sudo. Leaves nothing behind but the image.
#
#     tools/try_confined.sh [TESTS...]
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ADDON=private_source_manager
#: The Supervisor gives the profile this name, and the reviewer's inside of it keeps its own.
NAME=local_private_source_manager
SUPERVISOR=172.30.32.2 # nobody else is answered

[ "$(cat /sys/module/apparmor/parameters/enabled)" = Y ] || { echo "No AppArmor here"; exit 2; }
work=$(mktemp -d)
clean() {
  docker rm -f psm >/dev/null 2>&1 || true
  docker network rm psm-hassio >/dev/null 2>&1 || true
  sudo apparmor_parser --remove "$work/profile" >/dev/null 2>&1 || true
  sudo rm -rf "$work"
}
trap clean EXIT

arch=$(uname -m | sed 's/^x86_64$/amd64/') # as the Supervisor calls it
base=$(sed -n "s/^ *$arch: *//p" "$ADDON/build.yaml")
docker build -q --build-arg "BUILD_FROM=$base" -t psm-try "$ADDON"
sed "s/^profile private_source_manager /profile $NAME /" "$ADDON/apparmor.txt" > "$work/profile"
sudo apparmor_parser --replace --skip-cache "$work/profile"
sudo dmesg --clear

mkdir -p "$work"/{data,homeassistant,addons,x}
# Nothing can be installed in there, and that is as it should be.
docker run --rm -v "$work/x:/x" --entrypoint pip3 psm-try \
  install -q --root-user-action=ignore --target /x pytest pytest-asyncio
echo '{"log_level": "info", "update_check_interval_hours": 0}' > "$work/data/options.json"
docker network create --subnet 172.30.32.0/23 psm-hassio >/dev/null
docker run -d --name psm --network psm-hassio --ip 172.30.33.1 --tmpfs /tmp \
  --security-opt seccomp=unconfined --security-opt "apparmor=$NAME" \
  -v "$work/data:/data" -v "$work/homeassistant:/homeassistant" -v "$work/addons:/addons" -v "$PWD:/repo:ro" -v "$work/x:/x:ro" \
  psm-try >/dev/null

echo "--- It starts and answers"
if ! docker run --rm -i --network psm-hassio --ip "$SUPERVISOR" --entrypoint python3 psm-try - <<'PY'
import json, time, urllib.request

def ask(path, what=None):
    data = json.dumps(what).encode() if what is not None else None
    request = urllib.request.Request(f"http://172.30.33.1:8099/{path}", data=data,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return json.loads(answer.read())

for _ in range(30):
    try:
        print(ask("api/health"))
        break
    except OSError as err:
        last = err
        time.sleep(1)
else:
    raise SystemExit(f"It does not answer: {last}")
print("a key:", ask("api/credentials", {"label": "x", "kind": "ssh"})["fingerprint"])
PY
then
  docker logs psm 2>&1 | tail -30
  sudo dmesg | grep DENIED | tail -20 || true
  exit 1
fi

echo "--- Its tests, inside"
failed=0
# What asks a language model gets to see no folder but that one.
docker exec psm mkdir -p /data/cache/ai
docker exec -w /repo -e PYTHONPATH=/x:/opt/psm psm python3 -m pytest -q -p no:cacheprovider \
  -o pythonpath=/opt/psm --tb=short --basetemp /data/cache/ai/t "${@:-tests}" || failed=1

echo "--- What was denied"
if sudo dmesg | grep 'apparmor="DENIED"' | grep -F "$NAME" | sed -E 's/.*(operation=)/\1/; s/ (pid|fsuid|ouid)=[^ ]*//g' |
  sort | uniq -c | sort -rn | head -40 | grep .; then failed=1; else echo nothing; fi
exit $failed
