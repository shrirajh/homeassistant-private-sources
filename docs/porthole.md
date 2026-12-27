# Porthole

Porthole has a language model read code and say what it notices. It can look in, and cannot open or touch
anything. It reads extensions before they are installed or updated, and new versions of Home Assistant
before you install them. This is how it works, what it is not good for, and what is done about that. How to
use it is in the [manual](../private_source_manager/DOCS.md#porthole-an-ai-that-reads-the-code).

It needs a server that you name: any that speaks as OpenAI's does, also one of your own. Without one,
nothing of this happens and nothing is sent anywhere.

## Why, and why not more

A person who looks at an update of 5,000 lines sees little. A search for known patterns finds what somebody
thought of. A model reads all of it, and can say in a sentence what a change means. But it can be wrong in
both directions, and whoever writes code can write something in it for the model as well.

So its place is this:

1. [Airlock](airlock.md) limits what an extension can do, whatever anybody thinks of its code.
2. Heuristics and static analysis find what can be found by rules, in the same way each time.
3. Porthole comes after both. It adds, orders, and can hold something back. **It cannot allow anything,
   and it cannot take back or hide what the others have found.**

That leaves whoever fools it with very little: silence from the least important of the three.

## Design

- **It gets five tools:** list the files, read lines, search, report something, finish. None writes, runs or
  fetches anything.
- **Nothing else is there.** It runs in a program of its own with an empty environment, and sees a copy of
  the code that was made for it. It does not see your Home Assistant, its settings or its passwords.
- **What it reports has to fit.** Each note names a file and a line and quotes it. One whose words are not
  there is turned down.
- **It is tested each time.** After it has read something, it is shown one more file in which something is
  plainly wrong, without being told. It is another one each time. If it has nothing to say about that, the
  page says not to rely on its silence.
- **It says what it has not seen:** how many lines it has read, which files it could not read, and where it
  was not sure.

### Extensions

Each file of an extension is read, in parts if it is long. Of Python packages, which can be a hundred times
as much, it reads the places where the heuristics have found something. Nobody can read compiled code, but
if there is a source, in the repository or with the package, it reads that, and it gets what can be read off
the compiled file without running it: which libraries it needs, what it calls, and the text in it. Its notes are shown in a list, at
the permission that they are about, and at the line.

An automatic update waits until it has been read. It is installed right after that, unless there is a serious
note that the installed version did not have, something new that could not be read, or a test that was not
passed. Then it waits for a person. If the server does not answer, it waits as well.

What the minimum release age still holds back is read as well, after everything that could be installed. If
there is something serious in it, somebody is told days before it matters. By the time that it is old enough,
only what has changed since is left to read, such as a package that had to be replaced by an older one.

### New versions of Home Assistant

When a new version of Home Assistant or its operating system is offered, both versions are compared first,
without a model. That finds all functions that extensions can reach and that are new or have changed, all
changes in Home Assistant's own files and in the integrations that are used, new options of the Linux kernel,
and other versions of packages and programs. New risks in it are found by rules. Then the model reads each
difference, the riskiest first, and says what somebody may have to do about it. It works at night and goes on
the next one if it has to.

The same comparison, along with the reviewed list, is what `tools/triage.py` does for people who work on this
project.

## Implementation

| | |
|---|---|
| `reviewer/` | The program that talks to the model, in TypeScript, on top of [pi-durable](https://www.npmjs.com/package/@earendil-works/pi-durable). It keeps each conversation in a file, so that it can be paused and go on after a restart. It is built into one file, `app/psm/reviewer/reviewer.mjs` |
| `harness.py` | Starts that program, has the instructions and the hidden test, and checks what comes back |
| `ai.py` | Reviews of extensions: what is read, what was said, and what speaks against an automatic update |
| `compare.py` | What is different between two versions of Home Assistant or its system. A program of its own, for it takes some 300 MB |
| `triage.py` | Puts that into an order, asks about it, and writes the report |
| `ahead.py` | Does that by itself, at night |
| `scan.py`, `scan_js.py`, `suspicions.py`, `compiled.py`, `behaviour.py`, `depends.py` | What is found without a model |

What was said about a file is kept by its content, the model and the instructions. The same is not asked
twice, and a change to any of these asks again.

The program is held from outside too: by Node's permission model, with nothing but its own file and two folders
and no right to start anything, and by an AppArmor profile of its own. A key for the server is kept encrypted
and is only sent to the server that it was entered for.

## Limitations

| Limitation | What is done about it |
|---|---|
| **Code can talk to the model** (prompt injection), and get it to stay silent or to say something false. | Text that speaks to an AI, and characters that cannot be seen, are searched for by rules, and that finding stays. The model is told to report such text as a problem of its own. The hidden test shows if it has been silenced altogether. It has no tool that could do harm. A clever trick may still work, which is why nothing depends on it. |
| **It misses things.** No notes do not mean that the code is fine. | The page never says that something is safe. What the rules have found stands next to it, whatever it says. |
| **It raises false alarms,** and can sound sure of them. | It has to quote the line, and says how sure it is. Everything from it is marked as an AI's guess, with a way to the line. It can delay an automatic update, and never one that you install yourself. |
| **It sees one part at a time.** Something that is spread over several files, each of them harmless, can go unnoticed. | It can read and search the others. What such code does in the end still has to get past Airlock. |
| **It reads code, and not what the code fetches later.** | Loading code while running is something that the rules find. What such code can do is Airlock's business. |
| **Minified code** cannot be read by it. | These files are named. One that is new holds back an automatic update. The rules read minified JavaScript as well. |
| **Compiled code** cannot be read by it either. A source that comes along need not be what the file was made of, and what can be read off the file can be hidden. | The rules say if there is no source, and that is shown whatever the model says. New compiled code holds back an automatic update. Airlock runs none that you have not allowed. |
| **Of packages** it reads only the places that stand out, and at most 40 files. | The rules read all of every package, those included that are only needed by others. The page says how many files were left. |
| **Of the operating system** it reads the settings, scripts and patches for your kind of device. Linux and the programs in it are millions of lines by others. | The other versions are listed, and so is a file with the same name and another checksum. Files for other devices are listed as well. |
| **The hidden test** shows that it is awake, and not that it is right. | The page says no more than that. |
| **The code goes to the server** that you name, also that of private repositories. The names of changed files tell it which integrations you use. | Nothing is sent without a server, and it can be one in your own house. Its key goes nowhere else. |
| **How good it is depends on the model.** A small one overlooks more and is wrong more often. | The report can be copied, for a more capable model or a person to go on from. |
| **The AppArmor profile** has been compared with every file that the program opens. The automated tests have no system on which it is enforced. | Node's permission model holds the program to its files as well. |

## Changing it

These have to stay true: it gets no tool that writes, runs or fetches. What it says removes nothing and allows
nothing. Everything that it says is checked before it counts. It is tested each time. What it said, if repeated
in a notification, is put into our words, for its own may have been put into its mouth.

A change to what it is asked needs a higher `VERSION` in `harness.py`, or old answers are kept. The tests bring
a server of their own that says what the test wants. How to build and test it is in
[DEVELOPMENT.md](../DEVELOPMENT.md).
