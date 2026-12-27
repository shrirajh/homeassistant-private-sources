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

### Airlock

What it is, how it works and which file does what is in [docs/airlock.md](docs/airlock.md). It is in
`companion/psm_reloader/isolation`. The add-on prepares an integration for it in `app/psm/isolate.py`, and
`manager.py` starts one `host.py` for each.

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

`reviewed.json` lists what an extension in a process of its own reaches of Home Assistant, and
`objects.py` refuses the rest. What its parts mean is in [docs/airlock.md](docs/airlock.md#the-list).

- Put a function into `here` if it works in the extension's process, where it does no harm.
- What is fine for some things only gets a rule in `rules.py`, by its name.
- Members of classes from libraries are at the end, and were looked at by hand.
- Actions of other extensions are not on it, and are not refused.
- `app/psm/refused.json` has what there was and is not on the list, so that what is new can be told
  apart, and so that a review can say beforehand what an integration will be refused (`scan_names.py`).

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
of Home Assistant, along with the tests. It fails if there is something to look at in the beta, for
that is about to be released. For the development version it only says so in its summary. From what
there was in 2026, a month brings about 100 new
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
as an installer would, `compiled.py` tells what can be told of compiled files, and `behaviour.py`
goes by what was tried while running. Each kind of finding
has a name and a sentence in `FLAGS`. A new one needs a test with something that has to be found, and
one with ordinary code that must not be. Try it with some large packages too: a finding that every
library has helps nobody.

### Porthole

How it works, and the rules that a change has to keep, are in [docs/porthole.md](docs/porthole.md).

```bash
cd reviewer
npm ci --ignore-scripts
npm run check
npm run build      # writes one file into the add-on, commit the result
```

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

Whether it works is a question for a kernel that enforces it. CI builds the image, starts it as the
Supervisor would, and runs the add-on's tests inside of it. Anything that is denied fails the job:

```bash
bash tools/try_confined.sh      # needs Docker, sudo, and a kernel with AppArmor, so not WSL2
```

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
