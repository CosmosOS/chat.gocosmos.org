"""What some pieces answer when one does something with them.

The old tree of the forest knows about operating systems, somebody lives in
the mushroom, and the backpacks hold something else each time. build.py
writes these lines for the live server (walk.json), which picks one and tells
everyone on the map: they all read the same. The old tree's are said aloud too.

A fact is here with the page it was checked on, and says no more than that
page does. The two other lists are jokes. To add a line, add it there.

SPDX-License-Identifier: AGPL-3.0-or-later
"""

# The longest line: four rows of the bubble it is read in (web/bubbles.js)
MOST = 120

WIKIPEDIA = "https://en.wikipedia.org/wiki/"
FACTS = (
    ("A PC still wakes up in 1978: its processor starts in real mode, like an 8086.", WIKIPEDIA + "Real_mode"),
    ("The A20 line was switched by the keyboard controller. Yes, the keyboard's.", WIKIPEDIA + "A20_line"),
    ("A fault while handling a double fault is a triple fault. The processor gives up, and the PC reboots.",
     WIKIPEDIA + "Triple_fault"),
    ("The breakpoint INT3 is one byte, 0xCC, so that a debugger can put it over any instruction.",
     WIKIPEDIA + "INT_(x86_instruction)"),
    ("The MZ at the start of every .exe is Mark Zbikowski, who worked on MS-DOS.", WIKIPEDIA + "DOS_MZ_executable"),
    ("Pathfinder kept rebooting on Mars. The bug was a priority inversion.", WIKIPEDIA + "Mars_Pathfinder"),
    ("On 19 January 2038, at 03:14:07 UTC, signed 32-bit clocks run out of seconds.", WIKIPEDIA + "Year_2038_problem"),
    ("Since Skylake, Intel's Management Engine runs MINIX 3, underneath your own system.",
     WIKIPEDIA + "Intel_Management_Engine"),
    ("TempleOS runs everything in ring 0. No network drivers, 640 by 480, 16 colours.", WIKIPEDIA + "TempleOS"),
    ("Linux was announced as \"just a hobby, won't be big and professional like gnu\".", WIKIPEDIA + "History_of_Linux"),
    ("Write to 0xB8000 and a letter shows on the screen: VGA text is only memory.", WIKIPEDIA + "VGA_text_mode"),
    ("A boot sector ends with 55 AA. It is the first thing a BIOS looks for.", WIKIPEDIA + "Master_boot_record"),
    ("The BIOS loads one sector at 0x7C00 and jumps there. The rest is up to you.", WIKIPEDIA + "Boot_sector"),
    ("No screen yet? Write to port 0x3F8: COM1 is listening.", WIKIPEDIA + "COM_(hardware_interface)"),
    ("The BIOS puts IRQs 0 to 7 on vectors the processor keeps for its exceptions. So kernels move them.",
     WIKIPEDIA + "Intel_8259"),
    ("The PC's timer ticks at 1.193182 MHz, a third of the NTSC colour burst. Blame television.",
     WIKIPEDIA + "Programmable_interval_timer"),
    ("In 1992, Andrew Tanenbaum wrote that Linux was obsolete.", WIKIPEDIA + "Tanenbaum%E2%80%93Torvalds_debate"),
    ("Steve Ballmer wrote the Ctrl+Alt+Del screen of Windows 3.1. Not the blue screen of death.",
     "https://devblogs.microsoft.com/oldnewthing/20140909-00/?p=44123"),
    ("Dennis Ritchie on panic(): \"the machine crashes, and you holler down the hall, 'Hey, reboot it.'\"",
     "https://www.multicians.org/unix.html"),
    ("Ken Thompson moved his game Space Travel to a PDP-7 hardly anybody used. Unix began there.",
     WIKIPEDIA + "History_of_Unix"),
    ("Unix was rewritten in C in 1973, when people thought a system had to be in assembly.", WIKIPEDIA + "History_of_Unix"),
    ("Apollo 11's 1202 alarm: too much work for the computer. It restarted itself, and they landed.",
     WIKIPEDIA + "Apollo_Guidance_Computer"),
    ("Windows NT began on an emulated Intel i860, code name N10. Some of its authors say NT is N-Ten.",
     WIKIPEDIA + "Windows_NT"),
    ("In 2009, a machine checked the proof that the seL4 kernel does what its specification says.", WIKIPEDIA + "SeL4"),
    ("MINIX 3 has a reincarnation server: a driver that stops answering is replaced by a fresh copy.", WIKIPEDIA + "Minix_3"),
    ("\"You are not expected to understand this\", says a comment in Unix. It is about switching processes.",
     WIKIPEDIA + "A_Commentary_on_the_UNIX_Operating_System"),
    ("BogoMips: how many million times a second a processor can do absolutely nothing.", WIKIPEDIA + "Bogomips"),
    ("Daemons are named after Maxwell's demon, who sorts molecules and never rests.", WIKIPEDIA + "Daemon_(computing)"),
    ("Big-endian and little-endian come from Gulliver's Travels: which end of an egg does one break?", WIKIPEDIA + "Endianness"),
    ("Tony Hoare introduced the null pointer. He calls it his billion dollar mistake.", WIKIPEDIA + "Null_pointer"),
    ("The 286 could not leave protected mode. IBM had to reset it, through the keyboard controller.",
     WIKIPEDIA + "Protected_mode"),
    ("Unix counts the seconds since 1 January 1970, as if every day had exactly 86,400.", WIKIPEDIA + "Unix_time"),
    ("HLT stops the processor until the next interrupt. That is how a kernel does nothing properly.",
     WIKIPEDIA + "HLT_(x86_instruction)"),
)

# How the key of a piece begins -> what it answers. One does something with
# all of them (ACTS in scene.py)
SAYINGS = {
    "forest.tree.old": tuple(line for line, _ in FACTS),
    "forest.house.mushroom": (
        "Nobody home. Try port 443.",
        "Permission denied (publickey).",
        "Who is there? Wait for my SYN-ACK.",
        "One moment, somebody holds the lock.",
        "Come back later, I am waiting for a page from the disk.",
        "It is open. Check your permissions.",
        "Leave the parcel with the daemon.",
        "Whatever you sell, put it in /dev/null.",
        "Go away, I am in ring 0.",
        "Knock twice more and I reset.",
        "One guest at a time: this house is not thread safe.",
        "I heard you the first time. It is in the queue.",
    ),
    "forest.backpack": (
        "A floppy disk marked DO NOT FORMAT. It is blank.",
        "Half a sandwich. The other half is in swap.",
        "A serial cable. Somebody debugs out here.",
        "Mushroom soup, best before 19 January 2038.",
        "A rubber duck. It has heard worse bugs than yours.",
        "A USB stick. It goes in on the third try.",
        "A torch. Its batteries are in the other backpack.",
        "A map of the forest, torn along a page boundary.",
        "A book on writing a kernel in 21 days. The bookmark is on day 1.",
        "A sock. The pointer to the other one is null.",
        "A key marked root. It does not fit the tree house.",
        "A jar of semicolons. Somebody will miss one.",
    ),
}

# The lists that are said aloud as well (speech.py), and who speaks. A voice
# is drawn from that name as from a member's id: this one gets a man's, slow
# and low
ALOUD = {"forest.tree.old": "the old tree"}


def answering(scene, tileset):
    """Which piece answers with which list: its key -> how that list is named."""
    return {key: start for key in scene.furniture(tileset) for start in SAYINGS if key.startswith(start)}


def refused(scene, tileset):
    """What of these lines this manifest or a bubble does not bear, in words."""
    wrong, pieces = [], scene.furniture(tileset)
    for start, lines in SAYINGS.items():
        keys = [key for key in pieces if key.startswith(start)]
        if not keys:
            wrong.append(f"nothing begins with {start}")
        wrong += [f"one does nothing with {key}" for key in keys if not scene.act(key)]
        wrong += [f"{start} is also under {other}" for other in SAYINGS if other != start and start.startswith(other)]
        if len(lines) < 2:
            wrong.append(f"{start} would always say the same")
        wrong += [f"twice in {start}: {line}" for line in {line for line in lines if lines.count(line) > 1}]
        wrong += [f"not a line: {line!r}" for line in lines
                  if not (0 < len(line) <= MOST and line.isascii() and line.isprintable() and line == " ".join(line.split()))]
    for start, who in ALOUD.items():
        if start not in SAYINGS:
            wrong.append(f"{start} is said aloud and has no lines")
        if not who.strip() or who.startswith("@"):
            wrong.append(f"{start} is said by {who!r}: a name, and no member's")
    return wrong


def walk(scene, tileset):
    """The same for the live server (live.py, Voices)."""
    return {"lines": {start: list(lines) for start, lines in SAYINGS.items()}, "pieces": answering(scene, tileset), "aloud": dict(ALOUD)}
