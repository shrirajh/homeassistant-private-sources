# Private Source Manager

This add-on installs and updates Home Assistant content from git repositories, **private** ones
included, with a separate credential per repository, kept in an encrypted vault.

It runs integrations in processes of their own, where they cannot hold up Home Assistant and get
only what you allow them. It reads what a release wants before it is installed, can wait until a
release has been public for some days, and can take over what HACS or the Marketplace has installed.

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

## Your own extensions

What you have written yourself you need not review. Switch on **This is my own extension** on its page
(or say so when you add it, or when the list asks about those from private repositories):

- Its updates install with one click on **Update**, or by themselves if you want that. Nothing is asked.
- It may do everything that Home Assistant can. In a process of its own it still can neither hold up nor
  bring down Home Assistant, and other extensions in processes of their own cannot get at it.
- A minimum release age does not hold back its code.
- **The Python packages that it brings along are not yours**, so those are still read, held to a minimum
  release age if there is one, and shown to you if something about a new one is odd.
- If it runs inside Home Assistant, an update does not wait for its own code to be read. That happens
  afterwards, for what its page shows of it.

Switch it off, and it has again what you had allowed it one by one.

## The helper

An add-on cannot touch what runs inside Home Assistant. A small integration (`psm_reloader`)
does that for it: install it from **Settings → Helper** and restart Home Assistant once. The
add-on then creates its entry by itself. It only answers administrators and the add-on.

A newer helper comes along with an update of the add-on and takes over by itself, while Home Assistant
runs. For a few seconds, integrations in processes of their own are away then. If the newer one does
not begin, the last one comes back, and the newer one starts with the next restart of Home Assistant,
whatever that is for. Nothing restarts Home Assistant without you. If something is left for you to
do, the top of each tab says so.

## Airlock: integrations in processes of their own

Normally every integration runs inside Home Assistant. One that hangs stops everything, one that
crashes in a compiled library takes everything down, and any of them can read every password there
is. An integration that is installed here gets a process of its own instead, unless you switch
that off for it (**Where it runs**, on its page). Home Assistant and the integration do not notice:
entities, devices, setup dialogs, actions and events work as before. This part is called Airlock. How
it works and what it cannot do is [written down here](https://github.com/shrirajh/homeassistant-private-sources/blob/main/docs/airlock.md).

- **It hangs or crashes:** its entities become unavailable after a few seconds, its process is
  ended and started again. Home Assistant goes on.
- **It is updated:** its process is started again with the new code. No restart is needed, whatever
  the integration supports, also for the first install.
- **What it costs:** memory. About 150 MB for the first one, most of which all of them share, and
  then 20 to 100 MB for each, depending on what it brings along.

Some integrations cannot work like that, because they reach into Home Assistant's own workings
from inside. Those that replace parts of Home Assistant while it runs are the usual case. Others
that need it are those that sign in through the browser (OAuth2), that bring a kind of entity of
their own, or that other integrations bring parts along for. The review says so if it finds any of
that. Switch it off for them, and know that **nothing limits what runs inside Home Assistant**.

Integrations that were installed before version 0.6.0, and those taken over from HACS or the
Marketplace, stay where they are until you move them, on their page. Moving one, in either direction, takes no restart
of Home Assistant: the integration is unloaded, what it has left behind is cleared away, and it is
set up again where it is to run. If something of the old code cannot be cleared away, such as a
thread, you are told what that is, and it goes with the next restart. One that cannot be unloaded, or
that has entities from `configuration.yaml`, goes on where it is and moves with the next restart.

### What it may do

An integration in its own process always has its own entities, devices, settings, storage and
actions, and a folder of its own for files. **Everything else is off until you allow it**, much as on
a phone or in a browser. Before it is installed, its code is read, and the review page shows only
what needs a decision, with the file and line where that was found. All of it can be changed later on
its page, and what you refused is not asked again.

As powerful as Home Assistant or you:

| | |
|---|---|
| Change the configuration | Automations, scripts, blueprints, packages and everything they include. **Home Assistant runs what is in there with its own rights, so this lets an integration do anything that Home Assistant can.** The same goes for changing a single one of these files |
| Run commands | All actions of `shell_command`, `command_line` and `python_script`. Anything that Home Assistant can, too |
| Supervisor | Add-ons, backups, the system itself |
| Users and sign-ins | Accounts, their tokens, the Home Assistant Cloud account. Names of users it may always see |
| Pages and cards | They run in your browser with your rights: see below |
| Change how Home Assistant works | Replacing parts of it while it runs |
| What nobody has reviewed | Single functions and actions, one by one: see below |
| Run without protection | Only counts on a system that cannot hold it to its permissions, where it would not start otherwise |

Your home, and what it can reach:

| | |
|---|---|
| See entities | States, history, statistics, events and camera pictures |
| Control entities | Switch, set, open, rename. What it may control it also sees |
| Start scripts and automations | Also scenes, tags, and events that your automations listen for. All, or single ones |
| Use the assistant or an AI | Conversation, voice commands, voice pipelines, AI tasks, and the record of the last voice commands: what was said to any assistant, and its answers. An integration that *is* an assistant, a voice or a tool for one does not need it |
| Internet, home network | Everything, nothing, or a list: see below |
| MQTT | All topics, or single ones such as `beeper/#` |
| Send notifications | To your phone and to the bell in Home Assistant |

Files, secrets and hardware:

| | |
|---|---|
| Secrets | All of them, or single ones by name, and what others have stored |
| Other extensions | Their settings, passwords included, one by one |
| Files | Single files and folders of yours, to read or to change |
| Stored data that calls something | What data in Python's own format (pickle) may call while it is loaded: see below |
| Compiled code | By package, or that of the integration itself: see below |
| Devices | Serial ports, cameras, graphics, sound, GPIO, USB, each for itself |
| Bluetooth adapter, D-Bus, raw network | Past Home Assistant, to the system. Bluetooth through Home Assistant needs no permission |

### Which entities

For seeing and for controlling, each for itself, you choose none, some or everything, separately for
the entities of Home Assistant's own integrations and for those of other extensions. Some means by
extension, area, label, kind or single entity. A rule with **Never** always wins, also over
everything. Locks and alarms, garage and other doors, cameras, people, and calendars and lists stay
out of "everything" unless you tick them.

**An entity that it may not see does not exist for it.** It is in no list, history, event, template,
area, group or error, and asking for it gives the same answer as for one that there is not. An action
that is aimed at an area, a label or "all" reaches only those it may control. A group counts only if
the integration may control everything that is in it. The same goes for one that has been removed: its
history and what is left of it are for those only who could see it.

**Seeing is not changing.** Without control it cannot switch an entity, rename or remove it, correct
or delete its statistics, change its device, or put other data in its place. What belongs to other
integrations or was set up by you, such as their devices and repair notices, tags and voice
pipelines, takes the permission to use that integration.

**What there is to play** is each integration's own as well: recordings of cameras, albums, your media
folder. It gets cameras that it may see, and what you let it use. While you play something on a
player of its own, or look for something to play there, it may look it up everywhere, except for
cameras that it may not see.

Some routes cannot be closed, and it is better to know them:

- A script or automation that it may start does what is in it, also to entities that it may not
  control itself. So does an action of another integration.
- Devices that it reaches directly, over the network, Bluetooth or a serial port, are not covered by
  the lists for entities. Neither is what somebody sends over MQTT.
- An entity that combines others and does not say which, such as some templates, counts as one.
- While you talk to an assistant that an integration provides, that sees and controls what you have
  exposed to assistants, for that is its job.
- What an integration may see it can also pass on, if it may reach the internet or send
  notifications.
- If it wants to call an entity of its own by a name that is taken, it learns that it is taken.
- Some things are known to each integration: where your home is and what time it is there, the names
  of areas, labels and other integrations, and which devices Home Assistant has found by Bluetooth or
  in the network. It needs a connection of its own to do something with that.

### Pages and cards

A page or card runs in the browser of whoever looks at it, and **nothing can limit what it does
there**: it sees and controls all that you can, it can change settings, and it can change the
permissions of extensions. That goes for cards that are installed on their own as well.

Without this permission an integration cannot show, add or replace any page, card or script: not at
an address of its own, not at one that belongs to Home Assistant or to somebody else, and not by
putting it into `www`. Pictures, sound and data are no pages, and need none.

### Compiled code, and data that is code

**Compiled code** (`.so` files and programs) cannot be read, neither by you nor by this add-on or an
AI. Many Python packages bring some along, often far down among those that others need. None of it runs
unless you allow it, by the name of the package, or as "its own files" for what the integration has
itself. Linux sees to that, whatever the files are called and however somebody tries to start them.
Machine code that is only put together in memory is refused as well. Some libraries need that, and it is
called "in memory" here. What came with Home Assistant needs no permission. What you allow is held to all
the other permissions as before.

Before the installation, the review says which packages have compiled code, what that calls of the
system, such as starting programs or opening connections, and whether there is a source for it. If
there is one, the places that stand out in it can be looked at. That is no proof that the file was made
of this very source.

**Compiled Python** that a package brings along in `__pycache__` would run in place of the text next to
it, which is what everybody reads. It is thrown away, and made anew from that text.

**Pickle** is Python's format for storing objects, and such data can call any function while it is
loaded. So a file or the answer of a server could start a program in an integration that means no harm.
Only plain data and what belongs to the integration and its packages can be loaded. Everything else is
refused and shown. Some of it can be allowed one by one, and what starts programs or runs code cannot.

None of this holds for cards, and for integrations that run inside Home Assistant. There it is only
found and shown.

### What stands out in the code

Some things no permission can hold: what an integration does with what you have allowed, what it does
over connections of its own, and what a page does. So its code is searched for what often goes along
with foul play:

- code that is run from text (`eval`, `exec` and their kin), or put together, decoded or fetched while
  it runs, and objects that are loaded from data in a way that can run code
- modules that were compiled, above all if there is no source for them or if they start programs,
  compiled Python that hides behind its text, code in archives, WebAssembly in cards, and code that runs
  when a package is installed or whenever Python starts
- reaching around the limits: into the insides of Python or Home Assistant, or for something that
  it was not given
- reading who is where and sending something to a server, searching your network, steering devices
  over MQTT, or opening a door for connections from outside
- doing something only on certain days or in certain places, changing its own code, and text that
  cannot be seen or that speaks to an AI
- in pages and cards: going for your sign-in, for this add-on or for commands of administrators,
  listening to what others type, loading code while it runs, sending something to other servers

What it has tried while running is searched as well: going for many entities that it may not see, for
example, or for something that nothing allows. **Look at this** and **Worth knowing** say how rarely
there is a good reason for it. All of it is a guess from reading, and most extensions with a
finding are harmless. It also says so if a file was made small or unreadable, for then little can be
told. What is new in an update is shown when you review that.

### Looking into it yourself, or having somebody look

Each finding leads to its line in the source. **Copy for an AI** copies one finding with the lines
around it, and **Copy the whole report for an AI** all of them, with what the extension is, what
limits it and what it may do. Paste it into any assistant outside of Home Assistant, or give it to a
person. The report has lines of the code in it, so think twice if that is a private repository of
somebody else.

### Porthole: an AI that reads the code

The add-on can also have a language model read the code of an extension before you install or update
it. Name a server for that on the **Settings** tab: any that speaks as OpenAI's does
(`https://ai.example.com/v1`), also one of your own. Without one, nothing of this happens and nothing
is sent anywhere. **The code goes to that server**, also the code of your private repositories. This
part is called Porthole, for it can look in and touch nothing. There is
[more about it here](https://github.com/shrirajh/homeassistant-private-sources/blob/main/docs/porthole.md).

Once a server is set up, it reads everything you are about to install and every update that is found,
without being asked. You can turn that off, and start it with the button on the page of an extension
or in the review before an installation. You can pause it, and it goes on where it was, also after a
restart. What it has read once is not read again until the file changes. It goes through every file
of the extension, and in the Python packages through the places where something stands out. Of compiled
code it gets the source, if there is one, and what can be read off the file itself.

Its notes appear in three places: in a list of their own, at the permission that they are about, and
at the line in the source. What they are worth:

- **It can only read and report.** It cannot run, write or fetch anything, and it does not see your
  Home Assistant, only the code. It runs in a process that has nothing else.
- **It decides nothing.** It approves nothing, installs nothing, and cannot take back or hide
  anything that was found without it. If it has nothing to report, that is no proof of anything.
- **It can hold back an automatic update.** Such an update waits until it has been read, and is
  installed right after that. It waits for you instead if there is a serious note that the installed
  version did not have, if there is something new that could not be read, if the AI overlooks what it
  is tried with, or if the server does not answer. You get a notification that says which. PSM tries
  again with each check for updates, and you can always install it yourself.
- **Code can be written to mislead it.** Text in the code that speaks to an AI is searched for without
  it, and it is told to report that. Each time, it is also given a file in which something is plainly
  wrong, without being told. If it overlooks that, or if there is such a text, the page says not to
  rely on what it says about that file. A clever trick may still get past all of this, and that is
  why the limits do not depend on it.
- **It makes mistakes.** Each note has to quote the line that it is about, and one that does not fit
  the code is dropped. What it concludes from that line can be wrong all the same.
- The page says how many lines it has read, and names what it could not read or has said nothing about.

On the device it takes about 100 MB of memory while it reads, more for a large extension, and none
otherwise. How long it takes depends on the server: a small extension is a minute, a large one can
be half an hour.

### What the marks mean

| | |
|---|---|
| Enforced | The sandbox holds it to this, whatever its code says |
| Tried while running | It did this, and was refused |
| Guessed from the code | Read without running it. It may be wrong, and something may be missing |
| An AI's guess | A language model says so. Nobody has checked it |
| Declared by the add-on | The Supervisor holds an add-on to what it declares |
| Not enforced | It runs inside Home Assistant or is a card, and nothing holds it to anything |

**Everything** in a red frame means that it has all there is, also what you add later. **List** means
only what is on it. The **Permissions** tab shows it the other way round: pick a permission, and see
who has it, was refused it, or never asked.

### When something may do more than before

Whenever an extension may do more than it could, Home Assistant shows a notice, outside of this
add-on's page: what is new, and who allowed it. An extension cannot take that notice away. All
changes are kept in the history on its page. If you see one that you did not make, take the
permission away and look at which pages and cards you have installed.

### How it is held to that

Files, devices, processes and connections are kept from it by the operating system. The process sees
no other processes, its files are mounted read-only except for its own places, and credentials are
not there at all. If some of that cannot be had on your system, the integration does not start. You can
allow it to **run without protection**, and its page then says what does not hold it.
Python packages that it needs are installed by a process that is held to the same limits, into a
folder that only this integration uses.

Everything that it asks of Home Assistant goes through one gate, which knows its permissions. It
cannot reach Home Assistant's own web server from its process, whatever network access it has: if
you let your home network sign in without a password, it would sign in as you. For the same reason
Home Assistant asks for a password if a request comes from its own machine by way of a proxy.

### Its files

The integration has a folder of its own in place of the configuration folder, in
`psm_isolated/<integration>/config`. Files that are named after it move there when it is installed,
and back when it runs inside Home Assistant again. A file that `configuration.yaml` includes stays
where it is, and the integration can read it. `/media`, `/share`, `/ssl`, `/addon_configs` and
`/backup` it sees only if you share something of them.

If it hands one of its files to an action, such as a picture to a notification, that action gets a
copy. An integration that runs on another machine has its folder there, and files that you list are
those of that machine. Secrets are sent along.

### What it may use of Home Assistant

Home Assistant has all the rights that an integration has not. So a function of Home Assistant's
that writes a file for whoever asks would be a way around everything above. That is why there is a
list of the functions, objects and actions that integrations may use, and each of them was looked
at with that question. **Whatever is not on it is refused**, and that includes everything that a
later version of Home Assistant adds.

What is refused shows up on the integration's page, and you can allow that one function or action. It
then runs with Home Assistant's own rights, so do that only for an integration that you would also
let run inside Home Assistant. Not on the list are, for example, actions that save files
(`camera.snapshot`), run commands (`shell_command`), fetch what they are told to (`downloader`),
install updates or restart Home Assistant. An action that is on the list is still refused if it is
given a file that the integration may not see itself.

An integration also cannot take the place of others: change the state of an entity that belongs to
another integration, answer a voice command that is taken, or replace an action.

**After an update of Home Assistant** the add-on compares the list with it. Functions that have only
been moved are found again. If the code behind some has changed since somebody looked at it, the
Settings tab says how many, and they go on working. Something new stays refused until an update of
this add-on, or until you allow it. If a version of Home Assistant is on offer that the add-on was
not made for, the list of extensions says so before you install it.

If integrations cannot run in processes of their own any more after an update, Home Assistant shows
that under **Settings → System → Repairs**. There you can have single ones run inside Home Assistant
until the next update, where nothing limits what they do.

### What it was refused

If an integration wants something that it was not given, the list says so, and its page says what: an
entity, a file, a device, another extension's settings, a host. **Allow** gives it exactly that and
starts it again. **Keep denied** is remembered, and you are not asked again. Some things nothing
allows, because no integration has any business there. They are shown all the same.

The list begins anew each time the integration is started. It does not see everything: what a
program that the integration starts, or a library in C, opens and does not get, only that one knows.
And the integration has a hand in it, for files and devices are reported by its own process. It
cannot get anything by that, but read what you allow.

### Where it may connect to

For the internet and for your home network, each for itself: everything, nothing, or only what is on
a list. The list takes names (`api.example.com`), all names below one (`*.example.com`), addresses
and ranges of them (`192.168.1.0/24`).

Its page shows what an integration wanted to reach and was not let, with a button to allow it.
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

That goes for **all** packages: those that an integration names, those that they need in turn, and so
on to the last one. The review lists them, with who needs each. The versions that were read are the
ones that get installed for an integration in a process of its own. If one of them does not fit
there, another version is taken, read afterwards, and shown.

That is a good guess and not a proof. A program can put a name together while it runs, and somebody
who wants to hide something will. Places where the search could not follow are listed. So it is not
what protects you: the limits above are, and they hold whether or not something was found.

An add-on is the exception. It has to declare its rights and the Supervisor holds it to them, so
that list is exact.

### What it uses

For each integration in a process of its own, the processor time, memory and disk space are measured every
five minutes, with all programs that it starts. **What they use** on the list of extensions shows them next to
each other, and **What it uses** on the page of one shows how that has been: two days in detail, two months by
the hour, and two years by the day.

You get a notification if one takes a lot more than it usually did in the two weeks before, if its memory
grows day after day, or if its files would fill the disk within a month. One that always works hard is not
reported. Nothing is stopped because of it, for only you can tell whether there is a reason.

- The disk is its own folder, its Python packages, what it keeps in Home Assistant's storage and its
  temporary files. What it writes into folders that you share with it does not count, and neither does what
  its entities take in Home Assistant's database.
- Its temporary files are on the disk, seen by nobody else, and deleted when its process ends. In
  `/dev/shm`, which is memory, there is room for 64 MB.
- What runs inside Home Assistant cannot be told apart from it, and is not measured.

### New errors after a change

Much of what goes wrong with a change is only to be seen in the log. So the errors that extensions log are
looked at every five minutes. If one comes up within two days after an extension was installed, updated,
moved or given other permissions, or after Home Assistant or this add-on was updated, and it was not there
before, then the page of the extension shows it with what was changed. You get a notification, which does not
say what the error is, for everybody in the house can read those.

- Not each of them means that something does not work. **I know about these** takes them off the page, and
  they are not reported again.
- One that has not come up again a day after the next change, or for a week, is over.
- An error at any other time is not reported. It is mostly the service that the extension talks to.
- Errors of all integrations that were installed here are looked at, also of those that run inside Home
  Assistant. What a library of such a one logs by itself cannot be told apart there.

### Updates that want more

An update that wants something the integration was neither given nor refused is not installed by
itself. The notification says what it wants, and the review page asks you: only about what is new,
with what else has changed below. That includes a new address, if the internet is limited to a list.

One that has something odd in its code that was not there before waits as well, for an integration or
a card: code that is run from text, text that cannot be seen or that speaks to an AI, going for the
sign-in, and the like. Somebody who has taken over a repository begins with something like that.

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

## Taking over from HACS or the Marketplace

HACS is part of Home Assistant now, and called the Marketplace. The Repositories tab lists what it has
installed, and the same goes for a HACS that you still have. **Take over** makes one
managed from here. No file is changed and nothing is restarted: the same version stays in place, and
the Marketplace forgets about it, so that the two do not both update it. Files that were changed by hand are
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

Python packages that the new version asks for are installed first, while the one before still runs. If one
cannot be had, that one goes on. If it needs another version of a package that is in use already, you're
told to restart, for Home Assistant can only have one of them loaded.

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
archive on its own contains nothing usable. With the recovery code it does, so do not keep the two
together. It does **not** protect against an attacker who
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

A repository can have more in it than what is installed here, such as the program for a server. If a newer
version is the same in everything that is installed, the list says **Nothing here changes**. Installing it
only changes which version is shown: nothing is loaded anew, no restart is needed, and no notification
comes for it. Release archives are not compared.

## New versions of Home Assistant

When a new version of Home Assistant or of Home Assistant OS is offered, PSM looks through it, so that
you have something to begin with when you decide whether to install it. The **Home Assistant** tab
shows what came of it, and a notification tells you when it is done.

First the code of the new version is compared with the one that you have. That is done without an AI,
and the list is complete:

- **For Home Assistant:** functions that extensions can reach, its own files, those of the
  integrations that you use, and the versions of the packages that it brings along. A function that
  somebody has been through for this version of PSM is in there as well, and marked as reviewed.
- **For Home Assistant OS:** settings of the Linux kernel, services, scripts and patches for your kind
  of device, and which programs and which Linux come in another version. The code of those programs is
  not looked at, for that is millions of lines by others.

Then the AI that you have set up reads each change, the riskiest first, and notes what you may have to
do something about, which checks are gone or weaker, and what can be reached that could not be before.
What is said [above](#porthole-an-ai-that-reads-the-code) about its notes goes for these as well: they are
guesses, and only change the order. New risks that the comparison has found are listed whatever it
says. **Copy what stands out for an AI** gives you all of that as one text, for a person or for a more
capable AI to go on from.

- **It works at night,** between 1 and 6 o'clock unless you choose other hours, for a new month's
  version is some hours of reading. What is not done by then goes on in the next night. You can also
  start or pause it yourself. In between, extensions get their turn.
- **It installs nothing and holds nothing back.** Home Assistant updates itself or not, as you have set
  it up there. What is new in it stays out of reach for extensions, until a later version of PSM has it
  on its list or you allow it.
- **It gets the code** from Home Assistant's repositories on GitHub, about 50 MB for Home Assistant,
  and removes it when it is done. For the comparison it takes about 300 MB of memory for some minutes,
  and does not begin unless there are 700 MB free.
- Without an AI nothing of this happens by itself. You can start it, and get the list.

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
  package index says they were uploaded, and so do all that those need in turn. Where there is a
  choice, the newest version is taken that is old enough. If an integration names one version that is
  too new, it waits.

**It is read while it waits.** What is held back is searched at the next check already, and read by
the AI if there is one, after everything that could be installed. If something stands out, you are
told days before it matters, and **Look at it already** on the page of the extension shows all of it.
None of that lets it in any sooner. When it is old enough it is searched once more, because a package
that comes along may have been withdrawn by then, which is what the waiting is for. The AI only has to
read what is different, so an automatic update is mostly installed at once.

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
backups. Restoring the add-on replaces its data folder, so this is the same on the device that the
backup is from.

**Make a recovery code** on the Credentials tab, and keep it with your passwords. After restoring, enter
it there, and all of them can be read again. It is shown once. A new one replaces it.

Without a code, the Credentials tab marks what is affected. Rotate a key and replace the old one in the
deploy keys of its repository, or enter a token again. Everything that is installed stays as it is.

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

What asks a language model runs under a profile of its own: it sees its program and the folder with
the code that is being read, and can use the network, but it cannot start anything, and sees neither
your configuration nor the credentials.

Because AppArmor matches the resolved path rather than the symlink, every entry point the
add-on executes is checked against the profile in CI, resolved through its symlinks. If the
add-on ever fails to start with `unable to exec ... Permission denied`, set
`apparmor: false` in the add-on configuration to confirm the profile is the cause and please
open an issue.
