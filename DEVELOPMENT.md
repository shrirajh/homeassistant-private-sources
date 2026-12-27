# Development

Local development uses [uv](https://docs.astral.sh/uv/). The add-on image itself is built by
the Supervisor on the device and only uses pip, from a pinned `requirements.txt` exported
from the uv lockfile.

## Setup

```bash
uv sync
```

## Run locally

`PSM_DEV=1` disables the ingress peer check and redirects the Supervisor paths
(`/data`, `/homeassistant`, `/addons`) into `./.dev/`, so nothing outside the repo is touched.

```bash
PSM_DEV=1 uv run python -m psm
```

Then open <http://127.0.0.1:8099>.

Override individual paths with `PSM_DATA_DIR`, `PSM_HA_CONFIG_DIR`, `PSM_ADDONS_DIR`,
or move the whole sandbox with `PSM_DEV_ROOT`.

## Tests and lint

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
```

The helper integration (`private_source_manager/app/psm/companion/psm_reloader`) runs
inside Home Assistant, so its tests run in the official image (CI does the same):

```bash
docker run --rm --entrypoint sh -v "$PWD:/repo:ro" \
  ghcr.io/home-assistant/home-assistant:stable -c \
  'pip install -q pytest pytest-asyncio && cp -r /repo /tmp/repo && cd /tmp/repo &&
   python3 -m pytest -q -p no:cacheprovider companion_tests'
```

Keep `VERSION` in its `const.py` equal to the `version` in its `manifest.json`; the add-on
compares the copy it ships with the one Home Assistant runs.

### Extensions in processes of their own

`companion/psm_reloader/isolation` runs an extension outside Home Assistant. The add-on puts its
code into `psm_isolated/<domain>/`, with what it may do in `isolation.json`, and leaves a stand-in in
`custom_components/<domain>/` (`app/psm/isolate.py`). `manager.py` starts one `host.py` for each.

| File | |
|---|---|
| `link.py` | Carries Python objects, calls and exceptions across a socket |
| `guest.py`, `host.py` | The extension's process, and Home Assistant's side of it |
| `nursery.py` | Loads Home Assistant's code once and forks the processes, which share that memory |
| `access.py`, `confine.py` | What is allowed, and how the system enforces it |
| `objects.py`, `rules.py` | What it may do with what Home Assistant has |
| `sight.py` | Which entities there are for it, and which it may control |
| `doings.py` | Starting scripts, firing events, messages, the assistant |
| `handed.py` | Copies of its files for actions that open them |
| `owned.py` | What is somebody's besides entities: statistics, devices, issues, tags |
| `media.py` | What there is to play, and whose it is |
| `history.py` | What each may do, what has changed, and telling the user |
| `reviewed.json`, `reviewed.py` | The list that this goes by |
| `trace.py`, `compared.py` | Reading Home Assistant's code, and comparing it with the list |
| `packages.py` | Installing Python packages within the same limits |
| `parts.py`, `stand_in.py` | Doing without what Home Assistant no longer has |
| `network.py`, `names.py` | Where it may connect to, by BPF programs and a resolver |
| `web.py`, `addresses.py` | Its web addresses, and what is no page |
| `files.py`, `radio.py` | Storage and Bluetooth |
| `agent.py`, `machines.py` | Running on another machine |
| `gate.py` | Home Assistant's part of the network limits, on another machine |

Its tests need Linux and Home Assistant with `msgpack`. As root they also cover what the system
enforces, which is skipped otherwise:

```bash
python -m pytest -o asyncio_mode=auto --rootdir=isolation_tests isolation_tests
```

### Permissions

`app/psm/permissions.py` has all of them, with what they are called and in what order they are shown.
`app/psm/access.py` checks and changes what one extension has, which is written to its
`isolation.json`. What the page knows by a name there (`see:lock.front`, `topic:beeper/#`) is what a
refusal in the helper says would allow it (`{"see": "lock.front"}`).

An entity that an extension does not see is taken out at one place, where answers and calls leave
for its process (`Policy.hides`, `_sifted` and `_may_hear` in `link.py`), whatever they come from. If
it asks for one by its name, that name is changed on the way in, so that Home Assistant itself says
that there is none. So a new function needs nothing done for this, unless it gives away how many
there are or a text with names in it.

`scan.py` and `scan_js.py` read code before it is installed. They run in a process of their own,
import nothing of ours, and are guesses: nothing may depend on them that the sandbox does not hold.

### What extensions may use of Home Assistant

`reviewed.json` lists every function, attribute, method and action of Home Assistant that an extension
in a process of its own reaches, and `objects.py` refuses the rest. The question for each is: can it
write a file, run a command, open a connection or give away what another integration signs in with,
for whoever asks? What is fine for some things only has a rule in `rules.py`, by its name.

- `functions` run in Home Assistant. `here` are those that can as well run in the extension's process,
  where they do no harm: put a function there if that works. `by_name` are pure ones that both sides
  know by their name.
- `members` are attributes and methods by the class that has them, and `changed` those whose dicts and
  lists an extension may change. Those of a library are at the end, and were looked at by hand.
- `entities` are classes that Home Assistant makes one of for an entity of the extension's, and
  `provided` those that an extension hands over for Home Assistant to call.
- `actions` are those of Home Assistant's own integrations. Actions of others are not on it, and are
  not refused. `without` names what may not be given to one.
- `tools/refused.json` has what there was and is not on the list, so that what is new can be told
  apart.

**A person approves every entry.** `tools/review.py` finds, compares and flags, and decides nothing:

```bash
# What a function leads to, and which calls could not be followed
python tools/review.py show /usr/src/homeassistant homeassistant.core:StateMachine.get
# What is new or has changed. Fails if there is anything
python tools/review.py compare /usr/src/homeassistant --before /path/to/reviewed/homeassistant
# Once somebody has looked at it
python tools/review.py accept /usr/src/homeassistant homeassistant.core:Some.thing action:light.new \
  --also /path/to/the/other/reviewed/homeassistant
python tools/review.py refuse /usr/src/homeassistant --rest
python tools/review.py accept /usr/src/homeassistant --changed
```

New is also what has always been there and was out of reach: if something on the list returns an object,
calls back with one, or gives one to a method of the extension's, then the class of that has to be
looked at as well. Otherwise an extension may ask for a picture and is refused what is in it.

What a rule is asked about comes from the extension. It may be an object that says something else the
second time, or claims to be of another class. So decide by plain values, look at every argument, and
hand on what was looked at (`Said` and `_word` in `rules.py`).

Each entry has fingerprints of the code that was looked at: of that function and of all of Home
Assistant's that it calls, as far as they can be followed, without comments, formatting, docstrings
and annotations. A call that cannot be followed is listed as that. It does not count as harmless.
What implements a method in some other integration is not followed either.

`.github/workflows/ahead.yml` does the comparison every week with the beta and the development version
of Home Assistant, along with the tests. From what there was in 2026, a month brings about 100 new
names, and changes behind a sixth to a third of the entries, in 250 to 800 functions. Most of those
are behind actions of single integrations. The new risks, 25 to 50 of them, come first in the
report.

**In which order to look at it** is what `tools/triage.py` is for. It takes the same comparison, so all
of it is in there, and has a language model read each function that is new or has changed, with the
difference:

```bash
export PSM_AI_URL=https://ai.example.com/v1     # PSM_AI_MODEL and PSM_AI_KEY if the server needs them
uv run python tools/triage.py /path/to/new --before /path/to/reviewed --report it.md --json it.json
```

New risks that the comparison has found come first, whatever the model says. Then come those that it
has noticed something in, and then the rest. Its notes are leads for a person, or for a more capable
model that goes on from the report. It accepts nothing. An interrupted run goes on where it was, and
without `PSM_AI_URL` there is the list without notes. Keep the reports out of the repository: they
have what a model has said about Home Assistant's code, and nobody has checked it.

The app does something like it for its users, for each new version of Home Assistant and its system
(`ahead.py`). `compare.py` finds what is different, for both, and `triage.py` puts it into an order and
asks the model. The difference is that the app compares what somebody has with what they are offered,
whatever the reviewed list says, and looks at more than what extensions can reach. `compare.py` runs as
a program of its own and must not need more than the standard library. It reads the source of each
module when it needs it and keeps only the last ones (`_KEPT` in `trace.py`), for all of them would be
gigabytes on a device that has two.

### What stands out in the code of extensions

`scan.py`, `scan_js.py` and `suspicions.py` read code, `depends.py` finds all packages that come along
as an installer would, and `behaviour.py` goes by what was tried while running. Each kind of finding
has a name and a sentence in `FLAGS`. A new one needs a test with something that has to be found, and
one with ordinary code that must not be. Try it with some large packages too: a finding that every
library has helps nobody.

### Reviews by a language model

`reviewer/` is a small TypeScript program on top of
[pi-durable](https://www.npmjs.com/package/@earendil-works/pi-durable), which keeps each
conversation in an SQLite file, so that it can be paused and goes on later. `harness.py` starts it, and
`ai.py` decides what is read and keeps what was said.

```bash
cd reviewer
npm ci --ignore-scripts
npm run check
npm run build      # writes one file into the add-on, commit the result
```

The rules that it is built on, which a change must keep:

- **It gets five tools:** list, read, search, report, finish. None writes, runs or fetches. The code is
  read into memory at the start, and a tool looks a name up in that, so there is no path to go astray.
- **It is held from outside as well:** by Node's permission model (nothing but its program and two
  folders, no child processes, no addons), by an empty environment, and by an AppArmor profile.
- **Everything that it says is checked** before it counts: the file has to be the one that it was given,
  and the quoted words have to be there.
- **Nothing that it says removes anything.** What was found without it is shown as it was. There is no
  way for it to say that something is fine.
- **It is tested each time,** with a file that has something plainly wrong in it, after it has read the
  code. It is another one each time (`probe()` in `harness.py`). If it has nothing to say about that either, its silence is worth nothing.

A change to what it is asked needs a higher `VERSION` in `harness.py`, or old answers are kept. The
tests bring a server of their own that says what the test wants (`tests/test_ai.py`). They need
Node.js 22.19 or newer, and are skipped without it.

## Changing dependencies

`pyproject.toml` and `uv.lock` are the source of truth. After any dependency change,
regenerate the pinned file the image installs from and commit it:

```bash
uv export --no-dev --no-emit-project --no-hashes --no-annotate \
  -o private_source_manager/requirements.txt
```

Only add dependencies that publish `musllinux` wheels for **aarch64**. Anything else
compiles from source on the Home Assistant Green, which is slow at best and fails at worst.
This is why the architecture list is `aarch64` and `amd64` only: `cryptography` publishes no
musllinux wheel for armv7.

## Frontend

The panel is a Lit app under `frontend/`. Its build output is **committed** to
`private_source_manager/app/psm/static/` so the Supervisor never needs Node on the device.

```bash
cd frontend
npm install
npm run build      # writes into the add-on, commit the result
npm run typecheck
```

CI rebuilds the bundle and fails if the committed copy is stale.

`index.html` must keep the literal `<base href="/">` tag. The server rewrites it per request
from `X-Ingress-Path`, which is how relative URLs resolve inside the ingress iframe.

## Add-on manifest checks

```bash
uv run python tools/check_addon.py
```

Verifies `config.yaml` against `build.yaml`, `CHANGELOG.md` and the shipped files:
architectures agree, options all have schema entries, requirements are pinned, the s6 run
script is free of CRLF, `static/index.html` still carries its literal base href, and
`repository.yaml` does not leak a personal email address.

This replaces `home-assistant/actions/hassio-addon-lint`, which no longer exists.

## AppArmor profile

AppArmor enforces on the **resolved** path, so a rule matching a symlink grants nothing.
`/usr/bin/bashio` is a symlink to `/usr/lib/bashio/bashio`, and missing that cost one broken
release.

```bash
sudo apparmor_parser --skip-kernel-load --skip-cache \
  private_source_manager/apparmor.txt      # syntax
uv run python tools/check_apparmor.py      # coverage
```

Two permissions matter and both have shipped broken: `x` on the resolved path of every entry
point, and `m` on every shared object, because loading a library is an executable mmap and
`r` alone is not enough.

The check compares the profile against `tools/apparmor_targets.json`, which records what
each entry point resolves to plus the loader, all `ldd` dependencies and the compiled Python
extension modules. Every path is also re-checked with `x86_64` swapped for `aarch64`, so a
rule hard coded to one architecture fails here rather than only on the device. Refresh
whenever the base image or dependencies change:

```bash
uv run python tools/check_apparmor.py --from-image psm-test:local
```

Enforcement itself cannot be tested here: the WSL2 kernel Docker Desktop runs has no
AppArmor, so `docker run --security-opt apparmor=...` is a no-op. Syntax and coverage are
checked instead, and the profile only truly runs on Home Assistant OS.

## Icon and logo

Generated rather than hand drawn, so the design lives in code:

```bash
uv run python tools/make_icons.py
```

## Building the image locally

The Supervisor supplies `BUILD_FROM` from `build.yaml`. To reproduce a build on an amd64
workstation:

```bash
docker build \
  --build-arg BUILD_FROM=ghcr.io/home-assistant/amd64-base-python:3.14-alpine3.23-2026.11.1 \
  -t psm-test:local private_source_manager
```

## Line endings

`.gitattributes` forces LF. The s6 service scripts under `rootfs/` carry shebangs, so a CRLF
checkout on Windows would produce a container that fails to start.
