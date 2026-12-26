#!/usr/bin/env python3
"""The village's speech server: a line of a room, said aloud.

    speech.py             settings come from the environment (SETTINGS below)
    speech.py --healthy   asks the server running with those settings whether
                          it is well: exit 0 when it is (the container's check)
    speech.py --one       says one line, read from its input: what the server
                          starts for each line, apart from itself

The live server (live.py) asks it, for the pages of members, and nothing
else can: the stack puts it on a network of its own, with no way out.

    POST /speak   {"who": "@ada:gocosmos.org", "text": "hello everyone"}
                  200 audio/wav   the line, in the voice of who wrote it
                  204             nothing in it to say
                  400, 413        not a question it understands
                  503             too many at once, or the voice failed
    GET /healthz  {"ok": true, ...}

The voice is voxpopuli's (github.com/hadware/voxpopuli, MIT): espeak writes
the phonemes of the text and MBROLA says them with one of its recorded
voices. As on loult-ng (github.com/4577/loult-ng), where voxpopuli comes
from, each writer has a voice of their own, always the same: which of the
voices, how fast and how high are drawn from their id.

A line of chat is text that anybody wrote, and voxpopuli hands it to espeak
on a command line. Before that it is made one line of printable characters,
its links become a word, and its start loses whatever espeak would read as
an option of its own: "-f/etc/hostname" as a line would have that file read
aloud (prepare). Each line is then said by a process of its own, with
nothing in its environment, which gets a few seconds and is killed after.

espeak starts a MBROLA of its own at each line and ends without waiting for
it. In a container this server is the first process, the one such a process
is handed to, and nobody else would ever wait for it: each would keep its
place among the processes the container may have, until none is left and no
line is said any more. So there the server runs as a child, and the first
process only waits for whatever ends (nurse).

SPDX-License-Identifier: AGPL-3.0-or-later
"""
import hashlib
import http.server
import io
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import wave

SETTINGS = {
    "SPEECH_LISTEN": "0.0.0.0:8082",
    # MBROLA's voices a writer may get, by their names there, separated by
    # spaces. The rooms of the village are written in English: three American
    # voices. A voice says every line as its own language is read
    "SPEECH_VOICES": "us1 us2 us3",
    "SPEECH_MBROLA": "/usr/share/mbrola",
    "SPEECH_ID": "/village.id",
}

CHARS = 200             # of a line, what is said: the rest is cut off
SECONDS = 20            # the longest sound handed out
AT_ONCE = 2             # lines being said at the same time
WAIT_SECONDS = 4        # for one of those places
ONE_SECONDS = 6         # a line that is not said by then is given up
BODY_BYTES = 8192
VOICE = re.compile(r"[a-z]{2}[1-9]")
LINK = re.compile(r"https?://\S+", re.IGNORECASE)
# What loult-ng takes off both ends of a line. The dash is the one that
# counts: espeak reads an argument that starts with one as its options
EDGES = " -\"'`$();:."
# What the process that says a line knows of this one: where the programs are
ENVIRONMENT = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": "/nonexistent"}


def setting(name):
    return os.environ.get(name, SETTINGS[name])


def prepare(text):
    """What is said of a line: one line, printable, no longer than CHARS,
    that does not start with a dash. Empty when nothing is left to say."""
    text = "".join(sign if sign.isprintable() else " " for sign in text)
    text = LINK.sub(" link ", text)
    text = " ".join(text.split()).strip(EDGES)
    if len(text) > CHARS:
        space = text.rfind(" ", 0, CHARS + 1)
        text = text[:space if space > CHARS // 2 else CHARS]
    return text.strip(EDGES)


def voice_of(who, voices):
    """(voice, speed, pitch) of a writer, the same at each line: drawn from
    their id as loult-ng draws them from a visitor's cookie."""
    drawn = hashlib.sha256(who.encode("utf-8", "replace")).digest()
    return voices[drawn[1] % len(voices)], drawn[5] % 80 + 90, drawn[0] % 100


def clip(sound):
    """The wav MBROLA made, cut at SECONDS; b"" for one with nothing in it,
    None for anything else."""
    try:
        with wave.open(io.BytesIO(sound)) as read:
            rate, frames = read.getframerate(), read.getnframes()
            if read.getnchannels() != 1 or read.getsampwidth() != 2 or not 8000 <= rate <= 48000:
                return None
            if frames == 0:
                return b""
            if frames <= rate * SECONDS:
                return sound
            kept, shape = read.readframes(rate * SECONDS), read.getparams()
        cut = io.BytesIO()
        with wave.open(cut, "wb") as written:
            written.setparams(shape)
            written.writeframes(kept)
        return cut.getvalue()
    except (wave.Error, EOFError, ValueError):
        return None


def one():
    """Says the line given on the input, as {text, voice, speed, pitch}, to
    the output. Run by `say` below, never by a request itself."""
    import resource
    # Whatever the line makes espeak or MBROLA do, it ends: so much time of
    # a processor, so much memory, and no file written
    resource.setrlimit(resource.RLIMIT_CPU, (ONE_SECONDS, ONE_SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    asked = json.loads(sys.stdin.buffer.read())
    from voxpopuli import Voice
    name = asked["voice"]
    voice = Voice(lang=name[:2], voice_id=int(name[2:]), speed=asked["speed"], pitch=asked["pitch"])
    sound = voice.to_audio(asked["text"])
    # voxpopuli does not say when one of its two programs failed: the sound
    # is then empty, as it is for a line with nothing to say. A voice that
    # cannot say a plain word either has failed
    if clip(sound) == b"" and clip(voice.to_audio("ready")) == b"":
        sys.exit("the voice says nothing")
    sys.stdout.buffer.write(sound)


def say(text, voice, speed, pitch):
    """The wav of a prepared line, b"" when it holds no sound, None when it
    was not said. The process is the first of a group of its own, so that
    the programs voxpopuli starts are killed with it."""
    asked = json.dumps({"text": text, "voice": voice, "speed": speed, "pitch": pitch}).encode()
    try:
        child = subprocess.Popen([sys.executable, "-I", "-X", "utf8", os.path.abspath(__file__), "--one"],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 env=ENVIRONMENT, cwd="/", start_new_session=True)
    except OSError:
        return None
    sound = None
    try:
        sound, _ = child.communicate(asked, timeout=ONE_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    # Whatever the line started ends with it, said or not: the group is
    # named after the process, whose number no other can have taken yet
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    if sound is None:
        child.communicate()
        return None
    if child.returncode != 0:
        return None
    return clip(sound)


class Speech:
    def __init__(self):
        self.voices = setting("SPEECH_VOICES").split()
        folder = pathlib.Path(setting("SPEECH_MBROLA"))
        if not self.voices:
            raise ValueError("no voice")
        for voice in self.voices:
            if not VOICE.fullmatch(voice) or not (folder / voice / voice).is_file():
                raise ValueError(f"voice {voice!r} is not one of MBROLA's in {folder}")
        for program in ("espeak", "mbrola"):
            if not shutil.which(program, path=ENVIRONMENT["PATH"]):
                raise ValueError(f"no {program}")
        try:
            self.id = pathlib.Path(setting("SPEECH_ID")).read_text(encoding="utf-8").strip()
        except OSError:
            self.id = ""
        self.places = threading.BoundedSemaphore(AT_ONCE)
        self.count = threading.Lock()
        self.counts = {"said": 0, "silent": 0, "failed": 0, "busy": 0}
        self.started = time.time()

    def tally(self, name):
        with self.count:
            self.counts[name] += 1

    def try_out(self):
        """Each voice says a word: a server that starts can speak."""
        for voice in self.voices:
            if not say("ready", voice, 130, 50):
                raise ValueError(f"voice {voice} said nothing")

    def speak(self, who, text):
        """(status, wav, the voice it was said in)."""
        text = prepare(text)
        if not text:
            self.tally("silent")
            return 204, b"", ""
        voice, speed, pitch = voice_of(who, self.voices)
        if not self.places.acquire(timeout=WAIT_SECONDS):
            self.tally("busy")
            return 503, b"", ""
        try:
            sound = say(text, voice, speed, pitch)
        finally:
            self.places.release()
        if sound is None:
            self.tally("failed")
            print(f"not said: a line of {len(text)} characters, as {voice} {speed} {pitch}", flush=True)
            return 503, b"", ""
        if not sound:
            self.tally("silent")
            return 204, b"", ""
        self.tally("said")
        return 200, sound, f"{voice} {speed} {pitch}"

    def health(self):
        with self.count:
            return {"ok": True, "id": self.id, "up": int(time.time() - self.started), "voices": self.voices, **self.counts}


class Asked(http.server.BaseHTTPRequestHandler):
    server_version = "village-speech"
    sys_version = ""
    timeout = 10        # for a question to arrive whole

    def answer(self, status, body=b"", kind="text/plain", voice=""):
        self.send_response(status)
        if status != 204:
            self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if voice:
            self.send_header("X-Voice", voice)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            return self.answer(200, json.dumps(self.server.speech.health()).encode(), "application/json")
        self.answer(404)

    def do_POST(self):
        if self.path != "/speak":
            return self.answer(404)
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.answer(400)
        if not 0 < size <= BODY_BYTES:
            return self.answer(413)
        try:
            asked = json.loads(self.rfile.read(size))
        except (ValueError, OSError):
            return self.answer(400)
        who, text = (asked.get("who"), asked.get("text")) if isinstance(asked, dict) else (None, None)
        if not isinstance(who, str) or not isinstance(text, str) or not 0 < len(who) <= 255:
            return self.answer(400)
        status, sound, voice = self.server.speech.speak(who, text)
        self.answer(status, sound, "audio/wav", voice)

    def log_message(self, *arguments):
        pass    # what was said is nobody's to keep


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32


def nurse():
    """Makes the server a child of this process, which from then on only
    waits: for the server, whose end is its own, and for every process
    handed to it because its parent ended first."""
    server = os.fork()
    if server == 0:
        return
    for name in (signal.SIGTERM, signal.SIGINT):
        signal.signal(name, lambda *_: os.kill(server, signal.SIGTERM))
    while True:
        try:
            ended, status = os.wait()
        except ChildProcessError:
            os._exit(1)
        if ended == server:
            code = os.waitstatus_to_exitcode(status)
            os._exit(code if code >= 0 else 128 - code)


def main():
    if os.getpid() == 1:
        nurse()
    speech = Speech()
    speech.try_out()
    host, _, port = setting("SPEECH_LISTEN").rpartition(":")
    server = Server((host or "0.0.0.0", int(port)), Asked)
    server.speech = speech
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=server.shutdown, daemon=True).start())
    print(f"village speech {speech.id or '(no id)'}: voices {' '.join(speech.voices)}, on {host}:{port}", flush=True)
    server.serve_forever()


def healthy():
    """Whether the server that listens where the settings say answers that it is well."""
    port = setting("SPEECH_LISTEN").rpartition(":")[2]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=4) as response:
            return json.load(response).get("ok") is True
    except (OSError, ValueError, AttributeError):
        return False


if __name__ == "__main__":
    if sys.argv[1:] == ["--healthy"]:
        sys.exit(0 if healthy() else 1)
    if sys.argv[1:] == ["--one"]:
        sys.exit(one())
    if sys.argv[1:]:
        sys.exit(__doc__)
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"village speech: {type(error).__name__}: {error}")
    except KeyboardInterrupt:
        pass
