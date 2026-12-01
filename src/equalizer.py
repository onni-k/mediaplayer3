# ==============================================================================
#
# MediaPlayer3
#
# File        : equalizer.py
#
# Description :
#
#     Optional 10-band equalizer (1.6.000).
#
#     Enigma2's own playback service cannot be given an audio filter, so while the equalizer is switched on,
#     ServiceController plays through MediaPlayer3's own GStreamer pipeline instead:
#
#         playbin -> audioconvert -> equalizer-10bands -> audioconvert -> audioresample -> <audio sink>
#
#     Everything is optional. checkDependencies() reports what is missing (python3-pygobject, the GStreamer
#     typelib, the equalizer plugin ...) and installDependencies() offers to fetch it with opkg. When the
#     equalizer is off, or anything is missing, nothing here is used and playback is exactly as before.
#
# License     : GPL-3.0-or-later
#
# ==============================================================================

from __future__ import annotations

import os
import queue
import subprocess
import threading
from typing import Any, Dict, List, Optional, Tuple

from .logger import logger

BAND_COUNT = 10
BAND_LABELS = ("29 Hz", "59 Hz", "119 Hz", "237 Hz", "474 Hz", "947 Hz", "1.9 kHz", "3.8 kHz", "7.5 kHz", "15 kHz")
GAIN_MIN = -12
GAIN_MAX = 12

PRESETS: Dict[str, Tuple[int, ...]] = {
    "flat": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    "bass": (6, 5, 4, 2, 0, 0, 0, 0, 0, 0),
    "treble": (0, 0, 0, 0, 0, 1, 2, 4, 5, 6),
    "vocal": (-2, -1, 0, 2, 4, 4, 3, 1, 0, -1),
    "rock": (5, 4, 2, -1, -2, -1, 2, 4, 5, 5),
    "pop": (-1, 1, 3, 4, 3, 0, -1, -1, 1, 2),
    "jazz": (3, 2, 1, 2, -2, -2, 0, 1, 2, 3),
    "classical": (4, 3, 3, 2, -1, -1, 0, 2, 3, 4),
    "loudness": (6, 4, 0, 0, -2, 0, -1, -5, 5, 1),
}

# opkg packages tried (one by one, unknown names are skipped) when the user agrees to install
INSTALL_PACKAGES = (
    "python3-pygobject",
    "gstreamer1.0-plugins-good-equalizer",
    "gstreamer1.0-plugins-base-audioconvert",
    "gstreamer1.0-plugins-base-audioresample",
    "gstreamer1.0-plugins-base-playback",
    "gstreamer1.0-plugins-base-alsa",
)

_gst = None          # the Gst module once imported
_import_error = ""   # why it could not be imported


def _log(message: str) -> None:
    logger.info("[Equalizer] %s", message)


def _loadGst():
    """Import GStreamer through PyGObject once; returns the Gst module or None."""

    global _gst, _import_error

    if _gst is not None:
        return _gst

    try:
        import importlib

        importlib.invalidate_caches()

        import gi

        gi.require_version("Gst", "1.0")

        from gi.repository import Gst

        Gst.init(None)

        _gst = Gst

        _import_error = ""

    except Exception as error:

        _gst = None

        _import_error = str(error)

        _log(f"GStreamer is not usable from Python: {error}")

    return _gst


def checkDependencies() -> Tuple[bool, List[str]]:
    """Return (ok, missing) where missing is a list of short human readable descriptions."""

    missing: List[str] = []

    Gst = _loadGst()

    if Gst is None:

        missing.append("python3-pygobject / GStreamer typelib (" + (_import_error or "import failed") + ")")

        return False, missing

    for element, package in (
        ("playbin", "gstreamer1.0-plugins-base-playback"),
        ("audioconvert", "gstreamer1.0-plugins-base-audioconvert"),
        ("audioresample", "gstreamer1.0-plugins-base-audioresample"),
        ("equalizer-10bands", "gstreamer1.0-plugins-good-equalizer"),
    ):

        try:
            found = Gst.ElementFactory.find(element) is not None

        except Exception:

            found = False

        if not found:
            missing.append(f"{element} ({package})")

    return not missing, missing


def installDependencies() -> Tuple[bool, str]:
    """Run opkg for every package in INSTALL_PACKAGES; returns (everything_ok_now, text)."""

    lines: List[str] = []

    for package in INSTALL_PACKAGES:

        try:
            result = subprocess.run(
                ["opkg", "install", package],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=180,
            )

            output = (result.stdout or b"").decode("utf-8", errors="replace").strip()

            _log(f"opkg install {package}: exit {result.returncode}: {output[-300:]}")

            lines.append(f"{package}: {'OK' if result.returncode == 0 else 'failed'}")

        except FileNotFoundError:

            return False, "opkg not found on this system."

        except subprocess.TimeoutExpired:

            lines.append(f"{package}: timeout")

        except OSError as error:

            lines.append(f"{package}: {error}")

    ok, missing = checkDependencies()

    return ok, "\n".join(lines) + ("" if ok else "\nStill missing: " + ", ".join(missing))


def bandValues() -> List[int]:
    """Current gains (dB) from the configuration."""

    from .config import cfg

    return [int(getattr(cfg.equalizer.bands, f"band{index}").value) for index in range(BAND_COUNT)]


class GstEqualizerEngine:
    """
    Own GStreamer player with a 10-band equalizer; a thin player, all queueing lives in PlaybackController.

    1.6.000 (device log): GStreamer calls made on Enigma2's main thread (query_position/set_state) blocked it for
    several seconds at a time while another screen was open, which froze the whole GUI ("spinner"). So EVERY
    GStreamer call except creating the elements now runs on one private worker thread; the main thread only
    enqueues commands and reads cached values (position, duration, tags), and never waits for GStreamer.
    """

    PLAY_FLAG_AUDIO = 0x2

    POLL_SECONDS = 0.2

    def __init__(self) -> None:

        self._pipeline = None
        self._equalizer = None
        self._conv_in = None
        self._thread = None
        self._queue = queue.Queue()
        self._ended = False
        self._error = ""
        self._uri = ""
        self._tags: Dict[str, str] = {}
        self._info: Dict[str, str] = {}
        self._elapsed: Optional[float] = None
        self._duration: Optional[float] = None
        self._seek_target: Optional[float] = None
        self._paused = False

    # ------------------------------------------------------------------
    # Worker thread
    # ------------------------------------------------------------------

    def _ensureThread(self) -> None:

        if self._thread is None or not self._thread.is_alive():

            self._thread = threading.Thread(target=self._run, name="MP3EqualizerGst", daemon=True)

            self._thread.start()

    def _post(self, *command) -> None:

        self._ensureThread()

        self._queue.put(command)

    def _run(self) -> None:

        while True:

            try:
                command = self._queue.get(timeout=self.POLL_SECONDS)

            except queue.Empty:

                command = None

            try:

                if command is None:

                    self._poll()

                    continue

                name = command[0]

                if name == "quit":

                    return

                getattr(self, "_do_" + name)(*command[1:])

            except Exception as error:

                _log(f"worker error in {command}: {error}")

    # -- commands (worker thread only) ---------------------------------

    def _do_play(self, uri: str) -> None:

        Gst = _loadGst()

        self._pipeline.set_state(Gst.State.NULL)

        self._pipeline.set_property("uri", uri)

        result = self._pipeline.set_state(Gst.State.PLAYING)

        if result == Gst.StateChangeReturn.FAILURE:

            self._error = "set_state(PLAYING) failed"

            _log(f"set_state(PLAYING) failed for {uri}")

            self._pipeline.set_state(Gst.State.NULL)

    def _do_stop(self) -> None:

        Gst = _loadGst()

        if self._pipeline is not None:
            self._pipeline.set_state(Gst.State.NULL)

    def _do_pause(self) -> None:

        Gst = _loadGst()

        self._pipeline.set_state(Gst.State.PAUSED)

    def _do_resume(self) -> None:

        Gst = _loadGst()

        self._pipeline.set_state(Gst.State.PLAYING)

    def _do_seek(self, seconds: float) -> None:

        Gst = _loadGst()

        self._pipeline.seek_simple(
            Gst.Format.TIME,
            Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
            int(max(0.0, seconds) * Gst.SECOND),
        )

    def _do_bands(self, gains) -> None:

        for index, gain in enumerate(gains[:BAND_COUNT]):

            if self._equalizer is not None:
                self._equalizer.set_property(f"band{index}", max(-24.0, min(12.0, float(gain))))

    def _poll(self) -> None:
        """Read bus messages and refresh the cached position/duration (worker thread)."""

        Gst = _loadGst()

        if self._pipeline is None or Gst is None or not self._uri:
            return

        bus = self._pipeline.get_bus()

        while True:

            message = bus.pop()

            if message is None:
                break

            kind = message.type

            if kind == Gst.MessageType.EOS:

                _log("End of stream")

                self._ended = True

            elif kind == Gst.MessageType.ERROR:

                error, debug = message.parse_error()

                self._error = str(error)

                _log(f"GStreamer error: {error} ({debug})")

                self._pipeline.set_state(Gst.State.NULL)

            elif kind == Gst.MessageType.TAG:

                self._readTags(message.parse_tag())

            elif kind == Gst.MessageType.STATE_CHANGED and message.src == self._pipeline:

                self._readCaps()

        try:
            ok, value = self._pipeline.query_position(Gst.Format.TIME)

            if ok and value >= 0:
                self._elapsed = value / Gst.SECOND
                self._seek_target = None

            ok, value = self._pipeline.query_duration(Gst.Format.TIME)

            if ok and value > 0:
                self._duration = value / Gst.SECOND

        except Exception as error:

            _log(f"position query failed: {error}")

    # ------------------------------------------------------------------
    # Public API (main thread; never blocks on GStreamer)
    # ------------------------------------------------------------------

    def _makeSink(self, Gst):
        """Create the audio sink; 'auto' prefers alsasink, then GStreamer's own default."""

        from .config import cfg

        wanted = cfg.equalizer.output.value

        order = {
            "alsasink": ["alsasink"],
            "dvbaudiosink": ["dvbaudiosink"],
            "autoaudiosink": ["autoaudiosink"],
        }.get(wanted, ["alsasink", "autoaudiosink"])

        for name in order + ["autoaudiosink"]:

            sink = Gst.ElementFactory.make(name, "mp3_sink")

            if sink is not None:

                _log(f"Audio sink: {name}")

                return sink

        return None

    def _build(self) -> bool:

        Gst = _loadGst()

        if Gst is None:
            return False

        pipeline = Gst.ElementFactory.make("playbin", "mp3_eq_player")
        conv_in = Gst.ElementFactory.make("audioconvert", "mp3_conv_in")
        equalizer = Gst.ElementFactory.make("equalizer-10bands", "mp3_eq")
        conv_out = Gst.ElementFactory.make("audioconvert", "mp3_conv_out")
        resample = Gst.ElementFactory.make("audioresample", "mp3_resample")
        sink = self._makeSink(Gst)

        if not all([pipeline, conv_in, equalizer, conv_out, resample, sink]):

            _log("Could not create all GStreamer elements.")

            return False

        audio_bin = Gst.Bin.new("mp3_audio_sink")

        chain = (conv_in, equalizer, conv_out, resample, sink)

        for element in chain:
            audio_bin.add(element)

        for first, second in zip(chain, chain[1:]):
            first.link(second)

        ghost = Gst.GhostPad.new("sink", conv_in.get_static_pad("sink"))

        audio_bin.add_pad(ghost)

        pipeline.set_property("audio-sink", audio_bin)

        try:
            pipeline.set_property("flags", self.PLAY_FLAG_AUDIO)  # audio only: no video decode for cover art

        except Exception:
            pass

        self._pipeline = pipeline
        self._equalizer = equalizer
        self._conv_in = conv_in

        self.applyBands()

        return True

    def play(self, source: str) -> bool:

        if _loadGst() is None:
            return False

        if self._pipeline is None and not self._build():
            return False

        self._ended = False
        self._error = ""
        self._tags = {}
        self._info = {}
        self._elapsed = None
        self._duration = None
        self._seek_target = None
        self._paused = False

        if source.startswith(("http://", "https://", "file://")):
            uri = source
        else:
            uri = "file://" + os.path.abspath(source)

        self._uri = uri

        self._post("play", uri)

        _log(f"Playing {uri}")

        return True

    def stop(self) -> None:

        if self._pipeline is not None:
            self._post("stop")

        self._uri = ""
        self._elapsed = None
        self._duration = None
        self._paused = False

    def destroy(self) -> None:

        self.stop()

        self._post("quit")

        self._thread = None

    def pause(self) -> bool:

        if self._pipeline is None:
            return False

        self._paused = True

        self._post("pause")

        return True

    def resume(self) -> bool:

        if self._pipeline is None:
            return False

        self._paused = False

        self._post("resume")

        return True

    def isActive(self) -> bool:

        return self._pipeline is not None and bool(self._uri)

    def setBand(self, index: int, gain_db: float) -> None:

        if self._pipeline is not None and 0 <= index < BAND_COUNT:

            gains = bandValues()

            gains[index] = gain_db

            self._post("bands", gains)

    def applyBands(self, gains: Optional[List[int]] = None) -> None:

        if gains is None:
            gains = bandValues()

        if self._pipeline is not None:
            self._post("bands", list(gains))

    def getPosition(self) -> Tuple[Optional[float], Optional[float]]:
        """(elapsed, duration) in seconds from the worker's cache; None when unknown."""

        return self._elapsed, self._duration

    def seekTo(self, seconds: float) -> bool:

        if self._pipeline is None:
            return False

        self._elapsed = max(0.0, seconds)

        self._post("seek", float(seconds))

        return True

    def seekRelative(self, offset: float) -> bool:

        elapsed, _duration = self.getPosition()

        if elapsed is None:
            return False

        return self.seekTo(elapsed + offset)

    # ------------------------------------------------------------------

    def _readTags(self, taglist) -> None:

        for key, name in (("title", "title"), ("artist", "artist"), ("organization", "organization")):

            try:
                found, value = taglist.get_string(key)

                if found and value:
                    self._tags[name] = value

            except Exception:
                pass

        try:
            found, value = taglist.get_string("audio-codec")

            if found and value:
                self._info["codec"] = value

        except Exception:
            pass

        for key in ("bitrate", "nominal-bitrate"):

            try:
                found, value = taglist.get_uint(key)

                if found and value:
                    self._info["bitrate"] = str(value)

                    break

            except Exception:
                pass

    def _readCaps(self) -> None:

        try:
            pad = self._conv_in.get_static_pad("sink")

            caps = pad.get_current_caps()

            if caps is not None and caps.get_size() > 0:

                structure = caps.get_structure(0)

                found, rate = structure.get_int("rate")

                if found:
                    self._info["sample_rate"] = str(rate)

                found, channels = structure.get_int("channels")

                if found:
                    self._info["channels"] = str(channels)

        except Exception:
            pass

    def hasEnded(self) -> bool:
        """True once (and only once) the current track reached its end."""

        if self._ended:

            self._ended = False

            return True

        return False

    def getError(self) -> str:

        return self._error

    def getTags(self) -> Dict[str, str]:

        report = {"title": "Unknown", "artist": "Unknown", "organization": "Unknown"}

        report.update(self._tags)

        return report

    def getStreamInfo(self) -> Dict[str, str]:

        report = {"codec": "Unknown", "sample_rate": "Unknown", "bitrate": "Unknown", "channels": "Unknown"}

        report.update(self._info)

        return report


# ------------------------------------------------------------------
# Module level access
# ------------------------------------------------------------------

_engine: Optional[GstEqualizerEngine] = None


def isEnabled() -> bool:

    from .config import cfg

    return bool(cfg.equalizer.enabled.value)


def getEngine() -> GstEqualizerEngine:

    global _engine

    if _engine is None:
        _engine = GstEqualizerEngine()

    return _engine


def getActiveEngine() -> Optional[GstEqualizerEngine]:
    """The engine while it is playing something, else None (used by compatibility.py for tags/stream info)."""

    if _engine is not None and _engine.isActive():
        return _engine

    return None


def shouldUse() -> bool:
    """True when the equalizer is switched on and everything it needs is present."""

    if not isEnabled():
        return False

    ok, _missing = checkDependencies()

    return ok


def applyToEngine() -> None:
    """Push the configured gains to a running engine (called when the user edits a band)."""

    if _engine is not None:
        _engine.applyBands()


def savedGains() -> Optional[Tuple[int, ...]]:
    """The gains saved as the "Custom (saved)" preset, or None when nothing has been saved."""

    from .config import cfg

    try:
        values = tuple(int(part) for part in str(cfg.equalizer.saved.value).split(","))

    except ValueError:

        return None

    return values if len(values) == BAND_COUNT else None


def saveCurrentAsPreset() -> None:
    """Store the current gains as the "Custom (saved)" preset (does not write the config file)."""

    from .config import cfg

    cfg.equalizer.saved.value = ",".join(str(gain) for gain in bandValues())


def applyPreset(name: str) -> None:
    """Write a preset's gains to the configuration (does not save)."""

    from .config import cfg

    values = savedGains() if name == "saved" else PRESETS.get(name)

    if values is None:
        return

    for index, gain in enumerate(values):
        getattr(cfg.equalizer.bands, f"band{index}").value = gain

    applyToEngine()


def matchingPreset() -> str:
    """Name of the preset equal to the current gains, else 'custom'."""

    current = tuple(bandValues())

    for name, values in PRESETS.items():
        if values == current:
            return name

    if savedGains() == current:
        return "saved"

    return "custom"
