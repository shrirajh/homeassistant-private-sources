# Changelog

## 0.6.28

- **An integration in a process of its own can describe its input with every kind of rule.** It was ended
  when it used `ExactSequence`, `Unordered`, `SomeOf`, `Inclusive` or `Exclusive`, and did not start.
- `Union` keeps the function that picks the rule that is meant, and `Object` what it says of each attribute.
- Helper 1.4.19, which takes over by itself.

## 0.6.27

- **A review no longer asks for the network because an integration answers requests** that Home Assistant
  hands on to it. It took the web server's half of `aiohttp` for the half that goes out.
- One that opens a port of its own is asked about for your home network, and no longer for the internet.

## 0.6.26

- **An integration in a process of its own understands compressed requests** to its web addresses. They
  ended with an error 500.
- Helper 1.4.18, which takes over by itself.

## 0.6.25

- **An integration in a process of its own starts while states change**, as they do when Home Assistant
  starts. It could fail with a `KeyError` and a number then, and was not running until it was reloaded.
- What Home Assistant calls once and has no use for afterwards, such as a timer, is called also if the
  integration is busy at that moment. The log had `Error in a callback` instead.
- Helper 1.4.17, which takes over by itself.

## 0.6.24

- **An update of your own extension takes seconds.** If it runs inside Home Assistant, only the packages that
  it brings along are looked at before it is installed. Its own code is read afterwards, for its page.
- **Reading code takes a third of the time, and next to none for files that did not change** since the
  version before. The same is found.
- **An update leaves Home Assistant alone.** Reading takes two of the processors at the most, so that others
  are free on a small machine as well. New code is compiled in a process of its own while the old code still runs, and Home
  Assistant no longer goes through all of its packages for each update.
- What was read is not read again after ten minutes because one package is too large to be read.
- The bar moves while an extension's own code is read.
- Helper 1.4.16, which takes over by itself.

## 0.6.23

- A list of all devices or entities goes to an extension in a tenth of the time.
- A version such as `v1.2.0b3` is a prerelease, and comes before `v1.2.0`. Whoever has one installed is
  offered its release.
- Helper 1.4.15, which takes over by itself.

## 0.6.22

- **Home Assistant goes on while an integration moves** into a process of its own or back, and while the
  helper is replaced. Going through what the old code may have left behind could hold it up for some seconds
  on a small machine, and for each integration again.
- Helper 1.4.14, which takes over by itself. That once, it is still the one before that does the looking.

## 0.6.21

- **An error of an integration's own is what it is made of**, also from a process of its own. After one that
  says that something is not ready yet, Home Assistant tries again, and one that is meant for people is
  shown as such. Until now all of them were unexpected errors.
- Helper 1.4.13, which takes over by itself.

## 0.6.20

- **Integrations in processes of their own can look for devices in the network** with Home Assistant's own
  instance of `zeroconf`, and announce something there. The library is compiled and refused what stood in
  for it, so nothing was ever found.
- Those that connect to MQTT by themselves work if they may not reach the whole home network. Their library
  wakes its own thread over the network of the machine, and that was held back.
- One that waits for a device that does not answer is given 30 seconds, not 5, before its process counts as
  stuck. Home Assistant does not stand still for it.
- If the process of an integration does not start, its error in Home Assistant's log says why.
- Helper 1.4.12, which takes over by itself.

## 0.6.19

- **What the Marketplace has installed can be taken over** as it could from HACS, which it has replaced in
  Home Assistant. Until now it was not listed.
- Helper 1.4.11, which takes over by itself.

## 0.6.18

- **An integration in a process of its own that is told of a change of an entity finds that change made** when
  it looks. Until now it could find the state from before, if it had been looking at many: what it showed
  was one step behind, and it could miss that something had been opened or switched on.
- Integrations in processes of their own hear of events that they filter themselves. They heard of none.
- Helper 1.4.10, which takes over by itself.

## 0.6.17

- If a newer version changes nothing of what is installed here, but only other parts of its repository, it
  says so. Installing it needs no restart, and nobody is notified of it.
- An error of an integration in a process of its own is in Home Assistant's log with the file and line that
  it comes from and with its details, and each by itself.
- The browser's back button goes back to the page and the place that you came from.
- Whoever has chosen which entities an integration sees is not asked any more whether it may see all.
- Programs that no browser can run are no longer taken for pages that touch a sign-in, for using words like
  `access_token`.
- Helper 1.4.9, which takes over by itself.

## 0.6.16

- Your own extensions are no longer marked "Suspicious code" for what is in your own files. Their page shows
  what stands out in there, folded up.
- The mark says why when you point at it.

## 0.6.15

- **Python packages that are new in an update** are installed when an integration inside Home Assistant is
  updated without a restart, before the version that runs is taken down. Until now they were only
  installed at the next restart. If that fails, the version before goes on.
- If an update needs another version of a package that is in use already, it says that Home Assistant has to
  be restarted.
- Helper 1.4.8, which takes over by itself.

## 0.6.14

- **New errors after a change**: if an extension logs an error that it did not log before, within two
  days after it was updated, moved or given other permissions, or after Home Assistant or Private
  Source Manager was updated, its page shows it, and you get a notification.
- Helper 1.4.7, which takes over by itself.

## 0.6.13

- An integration in a process of its own can read history and statistics from the database.
- A plain function of such an integration that Home Assistant calls in a thread runs in a thread there
  as well.
- Allowing a group of entities by itself, such as those of one type, takes effect. Before, it was only
  shown as allowed. If that is so for one of yours, open its permissions and choose "Chosen".
- Helper 1.4.6, which takes over by itself.

## 0.6.12

- An integration in a process of its own can read Home Assistant's record of the last voice commands,
  with their timings and errors, if it has the permission "Use the assistant or an AI". It holds what
  was said to any assistant. The permission says so now.
- Helper 1.4.5, which takes over by itself.

## 0.6.11

- An integration in a process of its own no longer shows up as asking for the name of a user when it
  was only handed that user, for example with a request to one of its pages.
- It sees at once if a user is deactivated or gets other rights.
- Helper 1.4.4, which takes over by itself.

## 0.6.10

- Versions are shown by their tag or branch first and then the commit, also if just a commit was
  installed: "main 0d103bd". If the branch has gone on since, it says by how many commits.
- Whether an extension follows a branch, follows releases or is pinned is shown separately.

## 0.6.9

- Tools that one integration offers to assistants can be used by another one if both run in processes of
  their own.
- Offering tools to assistants takes the same permission as using one, "Use the assistant or an AI".
  Without it the integration works as before, and has no tools for them.
- A plain function of an integration in a process of its own that Home Assistant calls on its main
  loop can no longer hold it up.
- Helper 1.4.3, which takes over by itself.

## 0.6.8

- **Your own extensions**: mark one as yours, and its updates install with one click. Nothing is asked,
  and it may do everything. The Python packages that it brings along are still looked at.
- **Updates are easy to see**: a button in each row, all of your own at once, when it was last
  checked, and "Check again" on each page.
- Pages show at once what is known, and what is being read while it is read.
- If Home Assistant does not answer for a moment, the page says so and goes on by itself.
- **Helper updates take no restart** from this version (1.4.2) on: a newer one takes over while Home
  Assistant runs. Integrations in processes of their own are away for a few seconds then. If the
  newer one does not begin, the last one comes back.

## 0.6.7

- Fixes pages that never finished loading, and with them the tabs, when several things were asked of
  Home Assistant at the same time.

## 0.6.6

- **Moving an integration takes no restart** any more, neither into a process of its own nor back into
  Home Assistant. What it has left behind there is cleared away first.
- The review shows beforehand what an integration uses of Home Assistant that is not on the reviewed
  list, and which files of others it reads, so that you can decide before you install or move it.
- An integration in a process of its own can describe scripts with fields to an assistant.
- One that follows MQTT topics no longer logs errors when it is unloaded.
- What a new version of an integration adds for others, such as diagnostics or media, is there at once.
- If an integration was moved and does not start, the message says so, and what to do.
- Helper 1.4.1. It takes its place with the next restart of Home Assistant.

## 0.6.5

- **The helper updates itself** from this version (1.4.0) on: a newer one is put ready, and takes its
  place with the next restart of Home Assistant, whatever that is for.
- If the helper needs something, every tab says so, with a button to do it. A notification in Home
  Assistant tells you as well.
- For this version, update it once more: "Update and restart" at the top of Private Sources.

## 0.6.4

- The Credentials tab is a list that can be searched, by repository, key or fingerprint. What does not
  work comes first. Each credential shows what uses it, links to the deploy keys of its repository,
  and can be checked and renamed.

## 0.6.3

- **Recovery code**, on the Credentials tab: with it, credentials can be read again after a backup is
  restored. It is shown once and is not part of the backup.

## 0.6.2

- Fixes the start of the add-on on Home Assistant OS.
- After a backup is restored, the Credentials tab marks what has to be renewed.

## 0.6.1

- An integration that ran on another machine and was lost, by a power cut for example, could now and
  then not be started again until Home Assistant was restarted. Other encrypted connections of Home
  Assistant could break at the same moment. Both had one cause, which is gone.
- Update the helper (1.3.1) on the Settings tab and restart Home Assistant once to get this.

## 0.6.0

- **Airlock: integrations run in processes of their own**, unless you switch that off for one. One that hangs
  or crashes no longer takes Home Assistant with it, and updates need no restart. Integrations that
  are installed already stay where they are until you move them, in their details, which takes one
  restart.
- **Permissions, like on a phone:** an integration in its own process has its own entities, settings
  and folder, and everything else is off until you allow it: seeing entities, controlling them,
  starting scripts and automations, the assistant, notifications, MQTT, the internet, your home
  network, files, secrets, devices, the settings of others, the Supervisor.
- **Which entities:** none, some or everything, by extension, area, label, kind or single entity, for
  seeing and for controlling. One that an integration may not see does not exist for it: not in
  history, events, templates, areas or groups.
- **Pages and cards** are a permission as well, and among the riskiest, for they can do all that you
  can. Without it an integration cannot show or replace any page, card or script. The code of cards
  is searched for what stands out, such as going for your sign-in.
- **New pages:** one for each extension, one that shows who has which permission, and a review before
  anything is installed or an update wants more, with only what needs a decision. Each finding leads
  to its line in the source, and can be copied for an AI to look into.
- **What stands out in the code:** code that is run from text, compiled modules, text that nobody can
  see or that speaks to an AI, reaching around the limits, sending out who is at home, and more. That
  goes for integrations, cards and all Python packages, and for what one has tried while running.
  An automatic update that brings something like that along waits for you.
- **All Python packages are read,** also those that are only needed by others, and the versions that
  were read are the ones that get installed.
- **Compiled code is a permission,** by package, for nobody can read it. Linux does not run any that you
  have not allowed. The review shows what it calls and whether there is a source, and an AI gets both.
- **Data that is code:** what stored data in Python's pickle format may call while it is loaded is
  limited to plain data. Compiled Python that a package brings along is thrown away and made anew from
  the text that everybody reads.
- **Porthole: an AI can read the code** before you install or update something, if you name a server for that
  (Settings), which can be one of your own. It can only read and report. Its notes are shown next to
  the permission and the line that they are about. It decides nothing and takes nothing back.
  Automatic updates wait until it has read them, and for you if it notes something serious.
- **What each integration uses** of the processor, memory and disk is measured and kept over time, with
  graphs on its page. If one takes more than it usually does, you are told.
- **New versions of Home Assistant and its OS are looked through** when they are offered: what is
  different in the code, which new risks that brings, and what the AI notices, such as something that
  you have to do. It works at night, and the new **Home Assistant** tab shows it.
- **You are told** by Home Assistant itself when an extension may do more than before, and by whom.
  The history is kept.
- **A folder of its own** for each integration, in place of the one with everybody's configuration.
  Single files and folders, secrets by name, and what others have stored can be shared with it.
- **What it may use of Home Assistant** is a list that was gone through one by one. Everything else is
  refused, and so is whatever a later version of Home Assistant adds, until it has been looked at or
  you allow it. That goes for functions, objects and actions, such as those that save files, run
  commands or install updates.
- **Python packages** that an integration needs are installed within the same limits, and only for
  it. Home Assistant no longer installs them next to its own.
- **It cannot take the place of others:** neither change the state of an entity that belongs to
  another integration, nor replace its actions, voice commands or pages.
- **What it was refused** is shown, with a button that allows exactly that.
- **Network:** for each integration, the internet and your home network can be open, closed, or
  limited to a list of names (also `*.example.com`) and address ranges. The details show what it
  was not let to reach.
- **What a release wants** is read from its code and its Python packages before it is installed,
  without running any of it. Updates that want more than they were given wait for you. It also says
  so if something in it only works inside Home Assistant, such as signing in through the browser.
- **Taking over from HACS:** what HACS has installed can be managed from here instead, without
  changing or restarting anything.
- **Uninstalling** an integration that is set up asks whether its settings, keys and passwords are to
  stay. If not, Home Assistant removes them first, and the integration can clean up after itself.
  What Python has compiled of its files goes along with them.
- **Other machines:** an integration can run on another machine, next to the device it is for, held
  to the same limits.
- The minimum release age now covers all Python packages that come along with an integration. Where
  there is a choice, the newest version that is old enough is taken.
- **What the minimum release age holds back is read while it waits,** so you hear of anything odd days
  before it could be installed, and an automatic update has little left to wait for by then.
- A release archive that is replaced after you have looked at it is not installed. You are shown what
  is in the new one first.
- **Trusted certificates** (Settings): add the authority that signs the certificates of your own
  servers, and Home Assistant trusts it at once and at every start. After an update of Home
  Assistant this no longer takes a second restart. If one could not be loaded, a repair notice says
  so.
- **Updates of Home Assistant:** you are told if one is on offer that this add-on was not made for
  yet. If integrations cannot run in processes of their own after one, a repair notice says so, and
  lets you run single ones inside Home Assistant for the time being. If the helper does not answer
  at all, the add-on notifies you.
- The add-on now runs on Python 3.14, and brings Node.js along for the reviews by an AI, which run
  under an AppArmor profile of their own. The permissions of the add-on are unchanged.
- To get all of this, update the helper (1.3.0) on the Settings tab and restart Home Assistant once.

## 0.5.0

- The helper (1.1.0) notices when Home Assistant stops responding for about five seconds and
  writes down which integration was running, and where: in the log, and with the full stack in
  `psm_freezes/` in the configuration directory. If Home Assistant had to be restarted, a
  notification says so afterwards. It only watches, and never stops or disables anything.
- Update the helper on the Settings tab and restart Home Assistant once to get this.

## 0.4.0

- Minimum release age, per repository and off by default: a release is only installed once
  it has been public for a number of days. Age comes from the host's release date or from when
  the add-on first saw the commit, never from git's own dates, and a tag that moves starts a
  new clock. Updates, automatic updates and every install, pinned or by hand, respect it; what
  it holds back is shown with the date it becomes eligible. A `zip_release` archive must be
  old enough too.
- Exceptions let one exact commit in early, with a note saying why.
- The refs list shows how long each branch and tag has been public, tags first with the newest
  version on top.
- "Newest tag" only counts tags that name a version: the `untagged-<hash>` tags draft releases
  leave behind were ranked by the digits in their hash and could be installed as the newest.
- Pins are checked when set (a pin that does not exist is refused), commits are stored as full
  hashes and shown with their tags, e.g. `v1.2.3 (3f1469c)`. Automatic updates leave a pinned
  repository alone; previously every check reinstalled the pin and reported it as an update.
- Annotated tags are matched to the commit they point at.
- Updates compare commits: a second tag on the installed commit is no longer an update, and an
  installed prerelease is no longer offered the older stable release.
- No new permissions: the AppArmor profile and the add-on's rating are unchanged.

## 0.3.1

- Integrations published as a `zip_release` archive with their files at the archive's root
  (as HACS expects) install again; they failed with "no custom_components/<domain> directory
  found".

## 0.3.0

- Restart-free integration updates. A helper integration (`psm_reloader`, installed from the
  Settings tab, one restart) reloads an updated integration in place: unload its config
  entries, forget its code, set them up again. Repositories opt in with `psm.json`
  (`{"hot_reload": true}`); each repository has a switch to turn it off. Anything that fails
  falls back to "restart Home Assistant".
- No new permissions: the AppArmor profile and the add-on's rating are unchanged.

## 0.2.1

- Drop `ingress_panel` from `config.yaml`. It is not an add-on option: the Supervisor keeps
  it in its own per-add-on state and it is set by the **Show in sidebar** toggle on the
  add-on page. The Supervisor validates `config.yaml` with `extra=vol.REMOVE_EXTRA`, so the
  key was silently discarded and appeared to work while doing nothing.
- `tools/check_addon.py` rejects any key that is not in the Supervisor's add-on config
  schema, so an invented option fails the build instead of being quietly dropped.
- Document that the sidebar entry has to be enabled once by hand.

## 0.2.0

- Show the panel in the sidebar. `ingress_panel` was missing, so the panel existed but
  could only be reached through the add-on page.
- Follow the active Home Assistant theme. Ingress serves the panel in its own document, so
  nothing cascades in from the frontend; the theme is now fetched and applied to the root
  element, where custom properties inherit through shadow DOM. The built in palette also
  matches Home Assistant's own default light and dark values rather than approximating them.
- Remove the white border around the panel, caused by the iframe document keeping its
  default body margin with no background.
- Rolling releases actually roll. A repository tracking a branch reported its installed
  version as the available one, so `update_available` was permanently false and a moving
  branch never registered. The branch head is now the available version, and the channel
  can be switched between newest tag and a chosen branch after adding, with a branch picker.
- Clearing a repository's credential stores NULL rather than an empty string, which would
  have violated the foreign key onto credentials.

## 0.1.3

- Grant `k` on every writable path in the AppArmor profile. SQLite takes an fcntl advisory
  lock on any database it opens and an exclusive one to enter WAL mode, so without it the
  add-on died at startup with a misleading `database is locked`. Also grants `l`, for the
  hard links git makes when cloning a local repository.
- `tools/check_apparmor.py` now fails any rule that grants write without `k`, so a writable
  path that cannot be locked is rejected before it ships.

## 0.1.2

- Grant `m` as well as `r` in the AppArmor profile. Loading a shared library is an
  executable mmap, so read alone left the dynamic linker unable to map `libpython`,
  and the add-on exited with code 127.
- `tools/check_apparmor.py` now verifies mmap coverage for the loader, every `ldd`
  dependency and every compiled Python extension module, alongside the existing execute
  coverage. It also re-checks each path with `x86_64` swapped for `aarch64`, so a rule
  that hard codes one architecture fails the build instead of only failing on the device.

## 0.1.1

- Grant execute on `/usr/lib/bashio/**` in the AppArmor profile. `/usr/bin/bashio` is a
  symlink and AppArmor matches the resolved path, so the add-on could not start.
- Grant execute on `/opt/psm/psm/bin/**`, without which git could not run the askpass
  helper and token authentication would have failed.
- `tools/check_apparmor.py` resolves every entry point in a built image and fails if the
  profile does not cover it, so this class of gap cannot ship again.

## 0.1.0

First release.

- Install integrations, Lovelace cards, themes, python scripts, AppDaemon apps and Home
  Assistant add-ons from private git repositories.
- Per repository credentials: generated Ed25519 deploy keys, imported keys, or access
  tokens. Secrets are encrypted at rest and never reach a process listing or `.git/config`.
- Two credential tiers. Unattended credentials are wrapped by a key file and keep background
  updates running after a reboot. Protected credentials are wrapped by a passphrase that is
  never written to disk, so the vault locks on every restart.
- HACS compatible layout detection, including `hacs.json` handling for `content_in_root`,
  `filename`, `persistent_directory`, `zip_release` and a minimum Home Assistant version.
- Transactional installs with a sha256 file manifest. Uninstall refuses to delete files you
  have edited locally.
- Pinned host keys for GitHub and GitLab, with a scan and confirm flow for anything else.
- Periodic update checks with persistent notifications, skipping protected repositories
  while the vault is locked.
