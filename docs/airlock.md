# Airlock

Airlock runs an integration in a process of its own and decides what it can reach from there. It is
the part of Private Source Manager that everything else relies on. This is how it works, what it does
not do, and what is done about that. How to use it is in the [manual](../private_source_manager/DOCS.md#airlock-integrations-in-processes-of-their-own).

## Why

Home Assistant loads every integration into one Python process. Whatever one of them does, it does as
Home Assistant: it can read all passwords, change any file, and stop everything by not returning from
a function. Nothing within a Python process can prevent that. Code can always get at what is in the
same memory.

So there are three aims, in this order:

1. An integration gets what somebody has allowed it, and nothing else, whatever its code tries.
2. One that hangs or crashes takes nobody with it, and can be replaced without a restart.
3. Neither Home Assistant nor the integration has to be changed for that.

## Design

```
 Home Assistant                               one process for each integration
┌───────────────────────────────┐            ┌─────────────────────────────────┐
│ states, actions, registries   │            │ the integration, unchanged      │
│            ▲                  │   socket   │            │                    │
│            │                  │            │            ▼                    │
│  gate: list, rules, entities ◄├────────────┤ stand-ins for Home Assistant's  │
│                               │            │ objects                         │
└───────────────────────────────┘            └─────────────────────────────────┘
                                              files, devices, network, system
                                              calls: held by the Linux kernel
```

There are two walls, and neither trusts the process behind it.

**The kernel holds the process.** What it does by itself, with files, devices, connections and system
calls, is decided by Linux. It makes no difference whether that is done in Python, in a compiled
library or by a program that it starts.

**The gate holds what it asks for.** An integration needs Home Assistant's own objects to be of any
use. It gets stand-ins for them, and each access goes to Home Assistant as a question. That is where
it is decided. The process has no say in it, for nothing that is checked in there would mean anything.

**Everything is off to begin with.** An integration has its own entities, devices, settings, storage
and folder. All else has to be allowed, by somebody who sees what it is for.

**What is not known is refused.** Home Assistant has thousands of functions, and one that writes a file
for whoever asks would be a way around the first wall. So there is a list of those that may be used.
Each was looked at with that question, and a person has approved the list. What a new version of Home
Assistant adds is not on it, and so is refused.

## Implementation

It is in `private_source_manager/app/psm/companion/psm_reloader/isolation`, a part of the helper
integration. The add-on puts an integration's code into `psm_isolated/<domain>/`, with what it may do in
`isolation.json`, and leaves a stand-in in `custom_components/<domain>/`.

### The process

- `nursery.py` loads Home Assistant's code once and makes a copy of itself for each integration. The
  copies share that memory until they change it, so another one costs 20 to 100 MB and not 150.
- `confine.py` runs between the copying and the integration's first line. The process gets namespaces of
  its own for mounts, processes and shared memory. Files are read-only except for its own places,
  credentials are covered by something empty, and only a few harmless devices are there. `/tmp`,
  `/var/tmp` and `/dev/shm` are its own. It keeps four
  capabilities, for files of other owners and for low port numbers, and gives up all others for good. A filter refuses
  system calls that nothing ordinary makes, such as `ptrace`, `mount`, `bpf`, `io_uring_setup` and new
  namespaces.
- `rooms.py` makes a folder for each process, which has its `/tmp`, its home, its web socket, and what
  covers the things that it does not see. The process can write to the first three and not to the last,
  and the folder goes with it. If Home Assistant is ended all of a sudden, the next start cleans up.
- **Machine code** runs only if it came with Home Assistant, or if somebody has allowed it by the name of
  the package. All mounts but those with Python and the system's programs are marked so that nothing on
  them can be run, and each file that is allowed gets a mount of its own, on which it cannot be changed.
  Of the integration's own files only those count that are still as they were installed. Unless some is
  allowed, the filter also refuses memory that data can be written to and that is run afterwards. In Home
  Assistant's container that includes functions of Python's that are called from C (`ctypes`), and so it
  can be allowed by itself. `/proc` is read-only, for a process could write over its own code there.
- `pickled.py` is asked about each name that stored data wants to call. This one is in the process
  itself, for it protects the integration from its data, and not others from the integration.
- If any of this fails, the integration is not started.
- `network.py` puts it into a control group. Small BPF programs in the kernel look up the address of
  each connection and packet in a table. `names.py` answers all lookups of names, and only then opens
  the addresses of a name that is allowed.
- `packages.py` installs Python packages in a process that is held in the same way, into a folder that
  nobody else uses. What Python has compiled is always made there from the text, and never taken from a
  package.

### The link

- `link.py` carries objects, calls and exceptions over a socket, so that both sides see ordinary Python.
  Plain values are copied. Everything else is a stand-in that reports its real class, is the same one
  each time, and comes back as the real object.
- The integration may wait for Home Assistant. Home Assistant never waits for an integration without a
  deadline, and ends the process of one that misses it.
- `objects.py` has the list (`reviewed.json`) and refuses the rest. What is fine for some things only has
  a rule in `rules.py`. `sight.py` decides which entities exist for an integration, and takes the others
  out where answers leave, whatever they come from.
- `doings.py`, `handed.py`, `owned.py`, `media.py`, `web.py`, `addresses.py`, `files.py`, `kept.py`,
  `written.py`, `radio.py` and `searching.py` are for what needs more care than that: actions and events, files that are
  handed to actions, statistics and devices, media, web addresses, storage, Bluetooth and the
  search for devices in the network.

### The list

`reviewed.json` has some 3,500 functions, attributes, methods and actions. The question for each was:
can it write a file, run a command, open a connection or give away what another integration signs in
with, for whoever asks?

- `functions` run in Home Assistant. `here` are those that can as well run in the integration's process,
  where they do no harm. `by_name` are pure ones that both sides know by their name.
- `members` are attributes and methods by the class that has them, and `changed` those whose dicts and
  lists an integration may change.
- `entities` are classes that Home Assistant makes one of for an entity of the integration's, and
  `provided` those that an integration hands over for Home Assistant to call.
- `actions` are those of Home Assistant's own integrations. `without` names what may not be given to one.
- `only_with` has classes of which an integration is told nothing without a certain permission, such as
  the record of voice commands.

Each has fingerprints of the code that was looked at, with all that it calls, as far as that can be
followed. `approved` is the fingerprint of the whole list that a person has said yes to. The tests fail
if it is not the one that is there. How to keep the list is in [DEVELOPMENT.md](../DEVELOPMENT.md).

### Other machines, and doing without

`agent.py` runs integrations on another machine under the same limits, with `machines.py` on Home
Assistant's side and `gate.py` for the network there. `history.py` tells the user when one may do more
than before. If a new Home Assistant has changed under a part of this, `parts.py` leaves out that part and
says which, and the rest goes on.

## Limitations

What it does not do, and what is done about it. Where the right side says "nothing", that is meant.

### The walls themselves

| Limitation | What is done about it |
|---|---|
| All processes share one Linux kernel. A mistake in the kernel can be a way out. | Fewer ways to get at the kernel: hardly any capabilities, no way to get more, no new namespaces, and a filter on system calls. It is no virtual machine. |
| The gate is Python code that people have written. A function on the list may do more than somebody saw, or a rule may have a gap. | Refused unless listed. Rules go by plain values, look at every argument, and hand on what was looked at. Calls that could not be followed are shown to whoever reviews them, and do not count as harmless. |
| Code behind an entry of the list can change with a new Home Assistant. It goes on working then, or every update would stop integrations. | The Settings tab says how many have changed. The list is compared each week with the coming versions, and [new versions are looked through](porthole.md#new-versions-of-home-assistant) before you install them. What is new is refused. |
| It needs what Home Assistant OS allows its container. On other systems some of it may not be there. | Then the integration does not start. You can allow it to run without protection, one by one, and its page says what does not hold it. |
| There is no limit on processor time, memory or disk space, but for 64 MB in `/dev/shm`. | All three are measured, and you are told if one takes more than it usually does. One that does not answer is ended. If memory runs out, these processes are the first to go, before Home Assistant. Nothing keeps one from filling the disk. |
| Compiled code that you allow can do anything within the limits of its process, and nobody can read what that is. | It is off to begin with and allowed by name. The review shows what it calls of the system, whether there is a source, and if that starts programs or opens connections. All other permissions hold for it. |
| Without any compiled code of its own, an integration can still call what is in the libraries of Python and the system (`ctypes`). | That can be read in its code, and is shown. It gets no further than the rest of it. |
| What it has in `/tmp` is on the disk, and not encrypted. | Nobody else sees it, and it is deleted with the process. |

### What has been allowed

| Limitation | What is done about it |
|---|---|
| Airlock knows what an integration may do, and not why it does it. One that may see your entities and reach the internet can send the one to the other. | The two are permissions of their own, and the internet can be a list of names. The code is searched for files that do both before it is installed. |
| Some permissions are as good as all of them: changing the configuration, commands, the Supervisor, replacing parts of Home Assistant. | They are at the top, marked as that, and never suggested. |
| By MQTT one can switch devices without Home Assistant, past the lists of entities. | It is a permission of its own, with single topics if you like. |
| Two extensions that are in on it together can talk to each other within the machine, by sockets that have a name and no file. So one without internet can hand something to one that has it. | It takes two that were made for that. The code is searched for such sockets. Linux could close them, but not in the way that Home Assistant OS sets it up now. |
| Two services behind the same address of a large provider cannot be told apart. | Only addresses that an allowed name has just led to are open. |
| If all of the home network is allowed, a name that is not listed is asked for at your name server, to see whether it is in the house. A little can be told to the outside by such questions. | It takes that permission. With a list, only names on it are asked for. |

### What is out of its reach

| Limitation | What is done about it |
|---|---|
| Cards and pages run in your browser with your rights. That includes those of an integration that may show pages. | Showing pages is a permission, off to begin with. The code of cards is searched for what goes for your sign-in, and for WebAssembly, which nobody can read. Nothing holds them. |
| What runs inside Home Assistant is not limited: integrations that you leave there, or that were there before. | The page says that nothing limits it. Moving one takes a switch, and no restart. |
| Some integrations cannot work apart: those that replace parts of Home Assistant, sign in through the browser, bring a kind of entity of their own, or that others bring parts for. | The review says so before the installation, going by the code. |
| What a program or a compiled library was refused is not always shown, for the system does not say so. | Only the display suffers. It is refused all the same. |
| Private Source Manager itself has the rights to change Home Assistant, or it could not do any of this. | All of its code is here, the versions of what it uses are pinned, and its own container has an AppArmor profile. You still have to trust it. |

## Where the claims come from

`isolation_tests` try each of the ways out in a real Home Assistant, as an ordinary user and as root:
files, links, devices, networks, other processes, objects, actions, web addresses, media, history. CI runs
them with the oldest supported and the current version, and each week with the coming ones. If you find a
way out that is not listed here, please report it.
