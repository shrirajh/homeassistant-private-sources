# Private Source Manager

HACS only installs from public GitHub repositories. This add-on covers the gap: it installs
and updates Home Assistant content from **private** git repositories, using a separate
credential per repository, kept in an encrypted vault.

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

Integrations only load after a Home Assistant restart, offered as a button on the Settings
tab. Cards and themes take effect immediately.

## Restart-free integration updates

Integrations whose repository supports it can be updated without restarting Home Assistant.
This needs a small helper integration (`psm_reloader`) inside Home Assistant, because the
add-on itself can't touch Home Assistant's running code: install it from **Settings →
Restart-free updates** and restart Home Assistant once. The add-on then creates its entry by
itself.

After installing an update of such an integration, the add-on asks the helper to unload the
integration's config entries, forget its old code, and set the entries up again with the new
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

The helper only answers administrators (and the add-on), and refuses to reload itself or any
integration that ships with Home Assistant.

## When Home Assistant freezes

All integrations share one thread in Home Assistant, so one that never hands control back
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
integration, and reloading the add-on store after cloning a private add-on. Restart-free
updates need nothing more: the helper is written into the configuration directory like any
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
