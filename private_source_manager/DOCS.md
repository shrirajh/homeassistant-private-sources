# Private Source Manager

This add-on installs and updates Home Assistant content from git repositories, **private** ones
included, with a separate credential per repository, kept in an encrypted vault.

It runs integrations in processes of their own, where they cannot hold up Home Assistant and get
only what you allow them. It reads what a release wants before it is installed, can wait until a
release has been public for some days, and can take over what HACS has installed.

## Installation

1. Settings → Add-ons → Add-on Store → ⋮ → Repositories.
2. Add `https://github.com/shrirajh/homeassistant-private-sources`.
3. Install **Private Source Manager**. The Supervisor builds the image on the device, which
   takes a few minutes on a Home Assistant Green.
4. Start the add-on, then turn on **Show in sidebar** on its Info page.

That toggle is the only thing that puts the panel in the sidebar. An add-on cannot opt
itself in: the Supervisor keeps the setting in its own per-add-on state, defaulted off, so
it survives updates and reinstalls and has to be set once by hand. Until then the panel is
still reachable through **Open Web UI** on the same page.

## What it can install

| Category | Taken from | Installed to |
|---|---|---|
| Integration | `custom_components/<domain>/` | `/config/custom_components/<domain>/` |
| Lovelace card | `dist/`, else the matching root `.js` | `/config/www/community/<repo>/`, resource registered automatically |
| Theme | `themes/*.yaml` | `/config/themes/` |
| Python script | `python_scripts/*.py` | `/config/python_scripts/` |
| AppDaemon app | `apps/<name>/` | `/config/appdaemon/apps/<name>/` |
| Home Assistant add-on | the whole repository | `/addons/<name>/`, store reloaded automatically |

The category is detected from the repository layout and can be overridden. `hacs.json` is
honoured for `name`, `content_in_root`, `filename`, `hide_default_branch`, `zip_release`,
`persistent_directory` and a minimum `homeassistant` version, so repositories written for
HACS work unchanged.

Cards and themes take effect immediately. So do integrations with the helper, below; without
it they load after a Home Assistant restart, offered as a button on the Settings tab.

## The helper

An add-on cannot touch what runs inside Home Assistant. A small integration (`psm_reloader`)
does that for it: install it from **Settings → Helper** and restart Home Assistant once. The
add-on then creates its entry by itself. It only answers administrators and the add-on.

## Integrations in processes of their own

Normally every integration runs inside Home Assistant. One that hangs stops everything, one that
crashes in a compiled library takes everything down, and any of them can read every password there
is. An integration that is installed here gets a process of its own instead, unless you switch
that off for it (**Details → Process**). Home Assistant and the integration do not notice: entities,
devices, setup dialogs, actions and events work as before.

- **It hangs or crashes:** its entities become unavailable after a few seconds, its process is
  ended and started again. Home Assistant goes on.
- **It is updated:** its process is started again with the new code. No restart is needed, whatever
  the integration supports, also for the first install.
- **What it costs:** memory. About 150 MB for the first one, most of which all of them share, and
  then 20 to 100 MB for each, depending on what it brings along.

Some integrations cannot work like that, because they reach into Home Assistant's own workings
from inside. Those that replace parts of Home Assistant while it runs are the usual case. Others
that need it are those that sign in through the browser (OAuth2), that bring a kind of entity of
their own, or that other integrations bring parts along for. **Read it now** in their details says
so if it finds any of that. Switch it off for them.

Integrations that were installed before version 0.6.0, and those taken over from HACS, stay where
they are until you move them, under **Process** in their details. Moving one, in either direction,
takes one restart of Home Assistant, for the old code is still running inside it.

### What it may do

Before an integration is installed, its code is read, and you are shown what it wants and why: the
file and line where that was found. You decide what it gets. All of it can be changed later in the
details, and what you refused is not asked again.

An integration can always use Home Assistant as integrations do: states, actions, events, its own
entities, devices, settings, storage and web addresses. These it can only do if you allow it:

| | |
|---|---|
| Pages | Pages and cards of its own in Home Assistant. They run in your browser, with your rights |
| The Supervisor | Add-ons, backups, the system itself |
| Accounts | Users' sign-ins, and the Home Assistant Cloud account. The names of users it may always see |
| Credentials | `secrets.yaml`, `.storage`, private keys, the database. Its own storage it always has |
| Configuration | Changing `configuration.yaml`, automations and the like |
| Commands | All actions of `shell_command`, `command_line` and `python_script`. Single ones can be allowed instead |
| Home Assistant itself | Changing how it works while it runs |
| D-Bus, Bluetooth adapter, raw network | Past Home Assistant, to the system. Bluetooth through Home Assistant needs no permission |
| Devices | Serial ports, cameras, graphics, sound, GPIO, USB, each for itself |

Files, devices and processes are kept from it by the operating system: the process sees no other
processes, its files are mounted read-only except the configuration folder and its own places, and
credentials are not there at all. If some of that cannot be had on your system, the details say
what is **not confined**. Python packages that it needs are installed by a process that is held to the
same limits, into a folder that only this integration uses.

What this does not cover:

- A page or card that you allow runs in your browser with your rights.
- An integration may call Home Assistant's ordinary actions, for that is what integrations do: one
  that can switch your lights can also unlock your door, and one that can send a notification can
  send what it knows.
- Actions that come from your scripts, or from other integrations that you have added, are for every
  integration to call, whatever they do.

### What it may use of Home Assistant

Home Assistant has all the rights that an integration has not. So a function of Home Assistant's
that writes a file for whoever asks would be a way around everything above. That is why there is a
list of the functions, objects and actions that integrations may use, and each of them was looked
at with that question. **Whatever is not on it is refused**, and that includes everything that a
later version of Home Assistant adds.

What is refused shows up among what the integration was refused (below), and you can allow that one
function or action. It then runs with Home Assistant's own rights, so do that only for an
integration that you would also let run inside Home Assistant. Not on the list are, for example,
actions that save files (`camera.snapshot`), run commands (`shell_command`), fetch what they are told
to (`downloader`), install updates or restart Home Assistant. An action that is on the list is still
refused if it is given a file that the integration may not see itself.

An integration also cannot take the place of others: change the state of an entity that belongs to
another integration, answer a voice command that is taken, or replace an action.

**After an update of Home Assistant** the add-on compares the list with it. Functions that have only
been moved are found again. If the code behind some has changed since somebody looked at it, the
Settings tab says how many, and they go on working. Something new stays refused until an update of
this add-on, or until you allow it. If a version of Home Assistant is on offer that the add-on was
not made for, the list of repositories says so before you install it.

If integrations cannot run in processes of their own any more after an update, Home Assistant shows
that under **Settings → System → Repairs**. There you can have single ones run inside Home Assistant
until the next update, where nothing limits what they do.

### Some of it, and not all

Often an integration needs one thing out of many. Under **Show everything that can be allowed** you
can give it just that:

- **Files and folders**, to read, or also to change. That includes single files in `.storage`.
- **Secrets, by name.** It finds a `secrets.yaml` with only those in it.
- **What others have stored**, by the name of the file in `.storage`, for integrations that use
  Home Assistant's own functions for this.
- **Other integrations**, one by one: their settings, passwords included, and the objects that they
  keep in Home Assistant.
- **Actions**, one by one, that not every integration may call.
- **Functions of Home Assistant**, one by one, that nobody has reviewed yet.
- **A folder of its own.** It then no longer sees the configuration folder that everybody shares,
  nor `/media`, `/share`, `/ssl` and `/backup`, but for what you list.
  Files that are named after the integration move into its folder, and back when you switch this
  off. They are in `psm_isolated/<integration>/config`.

An integration that runs on another machine always has a folder of its own there. Files that you
list are those of that machine. Secrets are sent along.

### What it was refused

If an integration wants something that it was not given, the list of repositories says how many
things that were, and its details say what: a file, a device, another integration's settings, a
host. **Allow** gives it exactly that and starts it again. **Keep refusing** is remembered, and you
are not shown it again as something to decide. Some things nothing allows, because no integration
has any business there. They are shown all the same.

The list begins anew each time the integration is started. It does not see everything: what a
program that the integration starts, or a library in C, opens and does not get, only that one knows.
And the integration has a hand in it, for files and devices are reported by its own process. It
cannot get anything by that, but read what you allow.

### Where it may connect to

For the internet and for your home network, each for itself: everything, nothing, or only what is on
a list. The list takes names (`api.example.com`), all names below one (`*.example.com`), addresses
and ranges of them (`192.168.1.0/24`).

The details show what an integration wanted to reach and was not let, with a button to allow it.
That is also the way to find out what belongs on the list.

- The system's kernel decides, for the integration and every program it starts. Each time it starts,
  it is first checked that this works. If not, the integration does not run.
- Only the addresses that a permitted name leads to are open, and only after the integration has
  looked the name up. Two services behind the same address of a large provider cannot be told
  apart, so whoever may reach one may reach the other.
- What goes through Home Assistant itself is not limited by this: its shared discovery of devices,
  MQTT, and actions that send something.

### What reading the code can and cannot tell

Nothing of what is read is run. The integration's code and the Python packages it brings along are
searched for what they import, the addresses written in them, the programs they start, and the
files and devices they open.

That is a good guess and not a proof. A program can put a name together while it runs, and somebody
who wants to hide something will. Places where the search could not follow are listed. So it is not
what protects you: the limits above are, and they hold whether or not something was found.

An add-on is the exception. It has to declare its rights and the Supervisor holds it to them, so
that list is exact. A card is only searched for the obvious: addresses, and code that goes for
the sign-in of whoever looks at it.

### Updates that want more

An update that wants something the integration was neither given nor refused is not installed by
itself. The notification says what it wants, and the page asks you. That includes a new address, if
the internet is limited to a list.

## Other machines

An integration can run on another machine, next to what it is for: a Bluetooth or serial adapter
at the other end of the house, or simply a machine with more power. In Home Assistant it looks as if
it ran here.

1. **Settings → Other machines** shows a command. Run it on the other machine, which needs Docker.
2. `docker logs psm-agent` there shows a code. Enter it, with the machine's address.
3. Choose the machine under **Runs on** in the details of an integration.

The code lets each side know the other, and from then on they only talk to one another, encrypted.
It works like a password: whoever has it, and gets there before you, can pair with that machine.

What it may do and where it may connect to is the same there as here, and that machine holds it to
it. Its home network is the one that machine is in, and names are looked up as that machine does.

What is different are files. An integration there has a configuration folder of its own, and what it
writes into that stays on that machine, and is not in Home Assistant's backups. What it stores the
usual way, in Home Assistant's `.storage`, is kept here as ever.

If the machine cannot be reached, the integration's entities are unavailable until it is back. It
needs the same version of Home Assistant as here: after an update the page tells you to start the
container again with the new command.

## Taking over from HACS

If HACS is installed, the Repositories tab lists what it has installed. **Take over** makes one
managed from here. No file is changed and nothing is restarted: the same version stays in place, and
HACS forgets about it, so that the two do not both update it. Files that were changed by hand are
named, for the next update will replace them.

From then on updates come from here, with everything on this page: a minimum age, a look at what the
code wants, and, once you move it there, a process of its own.

HACS itself, templates, and add-ons from the add-on store cannot be taken over.

## Restart-free updates inside Home Assistant

Integrations in processes of their own need none of this. For one that runs inside Home Assistant,
the helper can still load an update without a restart, if its repository supports that. It unloads
the integration's config entries, forgets its old code, and sets the entries up again with the new
code. If anything goes wrong, nothing is half-done: you're told to restart, as before.

A repository opts in with a `psm.json` file in its root:

```json
{ "hot_reload": true }
```

Only opt in when everything the integration starts is undone by unloading its config entries
(services, listeners, tasks). Integrations set up from YAML or used by other integrations
should keep restarting. `hacs.json` is left to HACS: an extra key there could fail HACS's
validation. Each repository's **Apply updates without restarting** switch (on by default)
turns it off for that repository.

The helper refuses to reload itself or any integration that ships with Home Assistant.

## When Home Assistant freezes

All integrations inside Home Assistant share one thread, so one that never hands control back
freezes everything, and Home Assistant's own log just ends. The helper watches for that,
whether or not an integration was installed with this add-on. After about five seconds without
a response it logs an error naming the integration that was running and the line it was at, and
writes the full stack to `psm_freezes/freeze-<time>.txt` in the configuration directory. The
latest 20 reports are kept. They hold file names, line numbers and source lines, not values.

If Home Assistant recovers, the report says after how long. If it had to be restarted, a
notification points to the report once it is back.

It only watches: nothing is interrupted, disabled or restarted. The integration it names is the
one that was running, which is nearly always the cause but not always the one at fault. A
compiled library that blocks the whole interpreter also blocks the helper, and is not reported.

## Trusted certificates

Servers of your own may have certificates from an authority of your own, which nobody else
trusts. Add the authority's certificate under **Settings → Trusted certificates** (the text that
begins with `-----BEGIN CERTIFICATE-----`, never its key), and Home Assistant's connections accept
what it has signed.

The helper loads it into the running Home Assistant, there and then and at every start, so an
update of Home Assistant needs no second restart. It also goes into the container's own store, for
programs and libraries that read it there. Certificates are kept as files in `psm_certificates/`
in the configuration directory, and so are part of Home Assistant's backups.

An integration that connects before the helper has started may fail its first attempt; Home
Assistant tries again by itself. One you remove stays trusted until the next start. An integration
that makes TLS contexts of its own from a fixed list, instead of using Home Assistant's, is not
affected by any of this.

Whoever holds an authority's key can pass for any server, so add only one you know.

## Credentials

Each repository gets its own credential, so one leak exposes one repository.

**SSH deploy key.** The add-on generates an Ed25519 key and shows you the public half to
paste into the repository's deploy keys on GitHub or GitLab. The private half never leaves
the vault, and during a git operation is written only to `/tmp`, which is a RAM filesystem.
You can also paste an existing unencrypted key.

**Access token.** A fine-grained personal access token or project token. Tokens are handed
to git through an askpass helper, so they never appear in a process listing or in
`.git/config`. A token additionally unlocks release metadata and `zip_release` downloads
from the GitHub and GitLab APIs; a deploy key gives git access only.

## Credential tiers

Every credential sits in one of two tiers. You choose per credential.

**Unattended.** Encrypted with a key file on `/data`. Survives reboots, so these
repositories keep checking and installing updates without you being present.

**Protected.** Encrypted with your passphrase. The passphrase is never written to disk, so
the vault locks on every add-on restart and you must re-enter it before these repositories
can be reached.

Public keys, repository URLs, categories and installed versions are stored in plaintext, so
the UI stays browsable and deploy keys stay copyable while the vault is locked. Only the use
of a credential is blocked.

## What the encryption does and does not protect

Worth being precise about, because "encrypted at rest" is often oversold.

**Unattended tier** stops credentials appearing in a `grep` of `/data`, in the SQLite file,
in logs, and in Home Assistant backups. The key file is excluded from backups, so a backup
archive on its own contains nothing usable. It does **not** protect against an attacker who
already has root on the device, because the key file is sitting right there next to the
ciphertext.

**Protected tier** additionally protects against device theft and against an attacker who
holds both the backup and the disk, as long as the passphrase is strong. The realistic
attack is offline brute force, so the key derivation cost matters more than the login
lockout. The vault uses scrypt, calibrated at setup to take roughly 750 ms on your hardware.
Failed unlock attempts back off exponentially up to five minutes, and the counter survives
restarts.

**Neither tier** protects against another Home Assistant admin. Ingress means Home Assistant
has already authenticated whoever reaches this UI, and there is no second factor beyond the
passphrase.

**Memory.** The passphrase-derived key is held in a mutable buffer and overwritten on lock,
but Python cannot guarantee that no copy survives elsewhere in the process.

## Host key verification

GitHub and GitLab host keys are bundled and pinned, cross checked against
`https://api.github.com/meta`. Any other ssh host must be confirmed once: Settings → Trust a
git host scans the server and shows you the fingerprints. Check them against what the server
operator publishes before accepting. Accepted keys are appended to `/data/known_hosts`.

`StrictHostKeyChecking` is always on, so an unknown or changed host key fails the operation
rather than silently trusting it.

## Updates

Every `update_check_interval_hours` the add-on refreshes each repository and raises one
persistent notification listing what is available. Repositories marked **auto update**
install the new version themselves.

While the vault is locked, protected repositories are skipped and you get one reminder per
lock session, not one per check. Unattended repositories carry on.

Tag selection prefers stable releases and orders numerically, so `v1.10.0` is newer than
`v1.2.0`. A repository can instead track a branch, or be pinned to an exact tag, branch or
commit.

An update means a different commit: a second tag on the commit you already run is not an
update, and if you installed something newer by hand (a prerelease, or a release let in
early, see below), the older newest stable release is not offered as one.

## Pins

A pin holds a repository at one tag or commit. Pin a commit by its hash (an abbreviation is
expanded and stored in full, since a short one could later match a second commit); the pin
has to exist in the repository, and the add-on fetches once to look for it before refusing.
A commit is shown with the tags that point at it, for example `v1.2.3 (3f1469c)`.

Automatic updates never move a pin. Newer releases are still reported, in the panel as
"available, pinned" and in the update notification with the pin they are waiting on, but
nothing is installed until you change or clear the pin. For a `zip_release` repository a
commit pin installs the git tree at that commit, because release archives belong to tags.

## Minimum release age

For third party repositories you can hold back new releases until they have been public for
a number of days, because a compromised release is usually noticed and pulled within days.
It is off by default and set per repository under **Minimum release age**.

While it is on:

- The available version is the newest release that is old enough, so update notifications and
  **auto update** only ever see those. The newest release held back is shown with the moment
  it becomes eligible. A rolling repository installs the newest earlier head of its branch
  that is old enough.
- Every install of a younger commit is refused, including installing a ref by hand and
  installing a pin. The error gives the commit's age, the age required and when it can be
  installed.
- A `zip_release` archive has to be old enough as well, by the time the host says it was
  uploaded, because an archive can be replaced without changing git.
- The Python packages that an integration requires have to be old enough too, by the time the
  package index says they were uploaded. Packages that those bring along in turn are not looked at.

**How age is measured.** Never from the dates inside git: commit, author and tag dates are
written by whoever makes the commit and can say anything. A commit's clock starts at the
earliest of:

- the host's publication date of a release of a tag that points at it (GitHub and GitLab,
  read through their APIs; public repositories need no token), and
- the moment this add-on first saw a branch or tag point at it. Every fetch records each
  branch and tag with its commit.

A release date only counts if it fits what the add-on saw. If the add-on looked at the
repository after the release was published and the tag did not yet point at this commit, the
tag was moved (or an old release re-pointed at a new tag), so only the add-on's own sighting
counts. Moving a tag therefore starts a new clock. A commit that was never at the head of a
branch or tag takes the clock of the oldest head it is part of; one on no branch or tag at
all, such as a commit that only exists in a pull request, has no clock and needs an
exception.

When a repository is added, everything in it is first seen at that moment, so without
release dates from the host nothing in it is old enough until the minimum age has passed.
With release dates, existing releases count from their publication, which the add-on cannot
cross-check for tags that moved before it started watching. Repositories tracked before this
feature existed start their clocks at the first check after updating the add-on, so turning
it on later uses whatever history has been recorded by then.

**Exceptions.** For an urgent fix, add an exception: the full 40 character hash of one commit
and a note saying why. That exact commit can then be installed straight away, automatically
too; any other commit, including a later one, still waits. **Allow early** next to a held back
ref fills in its commit for you.

## Uninstalling content

Every installed file is recorded with its sha256. Uninstall removes only files that still
match what was installed and reports anything you have edited locally rather than silently
overwriting it. Empty directories are pruned, but shared ones such as `themes/` are never
touched.

If an integration is set up in Home Assistant, you are asked what is to become of that:

- **Remove the code only.** Its settings, keys and passwords stay in Home Assistant. Its entities
  show as unavailable, and all of it goes on where it was once it is installed again.
- **Remove what is set up as well.** Its settings, keys and passwords are gone after that. Home
  Assistant removes its entries first, while the code is still there, so an integration that cleans
  up after itself can do so. What it deletes in doing that, this add-on cannot know, and it says
  so. The history that Home Assistant has recorded stays, and the names and areas of its entities
  for 30 days in case you set it up again.

Files that an integration has written itself stay in both cases, unless its own clean-up removes
them.

## Options

| Option | Default | Meaning |
|---|---|---|
| `log_level` | `info` | `trace`, `debug`, `info`, `warning`, `error` |
| `update_check_interval_hours` | `6` | How often to check for new refs. `0` disables checking. |
| `auto_lock_minutes` | `0` | Idle minutes before the vault locks itself. `0` never auto-locks. |
| `notify_on_update` | `true` | Raise a persistent notification when updates are available. |

## Restoring from a backup

Protected-tier credentials restore normally, because their key is your passphrase.
Unattended-tier credentials do not, because the key file is deliberately excluded from
backups. After restoring to new hardware you will need to re-enter those credentials.

## Permissions

The add-on requests `hassio_role: manager`, which lowers its rating in the Home Assistant
UI. It needs that role for exactly two things: restarting Core after installing an
integration, and reloading the add-on store after cloning a private add-on. Everything else
needs nothing more: the helper is written into the configuration directory like any
other integration and called over the Core API the add-on already has. It also maps the
Home Assistant configuration directory and `/addons` read-write, because that is where the
content it installs has to go.

An AppArmor profile ships with the add-on. It reads broadly but writes only to `/data`, the
Home Assistant configuration directory, `/addons`, `/tmp` and `/run`, and denies writes to
the container's own account and ssh configuration.

Because AppArmor matches the resolved path rather than the symlink, every entry point the
add-on executes is checked against the profile in CI, resolved through its symlinks. If the
add-on ever fails to start with `unable to exec ... Permission denied`, set
`apparmor: false` in the add-on configuration to confirm the profile is the cause and please
open an issue.
