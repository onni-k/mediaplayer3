# ==============================================================================
#
# MediaPlayer3
#
# File        : mainscreen.py
#
# Description :
#
#     MainScreen
#
#     Primary application window of MediaPlayer3, replacing the Build
#     0003 Browser as the startup screen. MainScreen presents playback
#     status and information and provides access to every other
#     Screen. It never browses directories itself -- that is
#     BrowserScreen's job.
#
#     MainScreen owns the single, shared PlaybackController instance
#     for the lifetime of the application and passes it to every
#     Screen it opens, so playback state survives navigation between
#     screens (MainScreen <-> BrowserScreen <-> ...).
#
# Implements :
#
#     MAINSCREEN_SPEC.md v0.1
#
# Architecture :
#
#     ARCHITECTURE.md v0.3
#
# Project :
#
#     MediaPlayer3
#
# License :
#
#     GPL-2.0-or-later
#
# ------------------------------------------------------------------------------
# Change history
#
# 2026-07-12  Build 0004
#   - Initial version.
#
# 2026-07-13  Build 0004
#   - PVR key now also opens BrowserScreen: bound both "showMovies" and
#     "showInfobar" action names to pvrPressed(), since this keymap's
#     actual PVR-key action name was not "showInfobar" as originally
#     assumed and the PVR key had no effect on device.
#
# 2026-07-14  Build 0005
#   - Added a graphical progress bar, elapsed/remaining time labels and
#     a queue-position label, refreshed once per second by an eTimer
#     while playback is active (MAINSCREEN_SPEC.md "Progress Bar" /
#     "Screen Refresh"). eTimer is a base Enigma2 binding identical on
#     every image, so it is used directly here rather than through
#     compatibility.py -- unlike the position/duration values it
#     drives, which do go through PlaybackController ->
#     ServiceController -> compatibility.py.
#   - Added Previous/Next Track remote key handling, forwarded to
#     PlaybackController.
#   - All four new "User Interface" settings (show progress bar /
#     elapsed time / remaining time / playback state) are applied on
#     open and re-applied every time a child Screen closes, so a
#     change made in SettingsScreen takes effect immediately.
#
# 2026-07-14  Build 0005 (device test fix)
#   - Next/Previous Track keys had no effect on device: a real test
#     showed the physical track-skip buttons produced no ActionMap
#     match at all with only "next"/"previous" bound. Now bound via
#     compatibility.getNextTrackKeyActionNames() /
#     getPreviousTrackKeyActionNames(), which add "nextBouquet"/
#     "prevBouquet" (Enigma2 core keymap.xml's actual action names for
#     KEY_NEXT/KEY_PREVIOUS in "InfobarActions") as further candidates
#     -- same pattern as the earlier PVR key fix.
#
# 2026-07-16  Build 0005 (device test round 2)
#   - Added seeking: FASTFORWARD/REWIND (long step) and LEFT/RIGHT
#     (short step) now seek within the current track via
#     PlaybackController.seekForward()/seekBackward(). Previously
#     unbound entirely, which made Enigma2 show its native "unhandled
#     key" indicator for these keys.
#   - Added a cover art Pixmap widget: shows cover.jpg/cover.png/
#     folder.jpg/folder.png from the current track's directory when
#     present. Plain Components.Pixmap/Tools.LoadPixmap usage,
#     unrelated to the GStreamer playback backend.
#   - Total track duration is now shown before the "Track N / M" text
#     (queueposition label), per user feedback.
#
# 2026-07-17  Build 0005 (device test round 3)
#   - Cover art rewritten to use ePicLoad instead of raw LoadPixmap:
#     photos from a real device test showed the unscaled image only
#     displaying its zoomed top-left corner. ePicLoad decodes and
#     scales asynchronously to fit the widget (see
#     _onCoverArtDecoded()). setPara()'s exact scale_mode semantics
#     are not yet confirmed on this device -- see
#     docs/Claude_notes_build0005.txt.
#   - Cover art is now a full-window background (skin `cover` widget,
#     0,0 700x460, zPosition -1, behind all text) instead of a small
#     side thumbnail, so it visually replaces whatever background was
#     showing through MainScreen's window. That background is the
#     box's own generic audio-playback picture, drawn outside
#     MediaPlayer3's window in the video/background layer -- not
#     something ServiceApp (a playback *backend*, unrelated to
#     graphics) or any Python Screen code can reach directly; painting
#     our own opaque cover art across the window is what overrides it.
#
# 2026-07-17  Build 0005 (device test round 4)
#   - Text widgets (version/media/meta/status/elapsed/remaining/
#     queueposition/hint) now use transparent="1" in the skin. A real
#     device screenshot showed the cover art background hidden behind
#     each text row's own opaque Label background -- Enigma2 Label
#     widgets paint an opaque backdrop by default, so the cover art
#     was only visible in the gaps between text rows.
#   - Added backgroundColor="#000000" on the <screen> itself, so any
#     area not covered by an opaque widget (letterboxed cover edges,
#     etc.) is solid black instead of letting the box's native
#     background bleed through -- matches the user's report that the
#     default background showed through "everywhere".
#   - Added compatibility.connectPictureDataSignal(): checked
#     github.com/oe-mirrors/yampmusicplayer and github.com/mx3L/
#     mediaplayer2 per user request; found a documented real-world bug
#     report showing ePicLoad.PictureData needs ".get()" on some
#     Enigma2 bindings and not on others. Connecting the signal now
#     tries both forms defensively (see
#     docs/Claude_notes_build0005.txt for what could and couldn't be
#     retrieved from those repos).
#
# 2026-07-17  Build 0005 (device test round 5)
#   - MainScreen is now a genuinely full-screen window (position 0,0,
#     size = getDesktop(0).size()) instead of a small centered box.
#     A real device photo showed the box's own background still
#     visible around MainScreen's window edges -- normal Enigma2
#     behaviour for any non-fullscreen window, not fixable from
#     inside a smaller window. The whole skin (_buildSkin()) now
#     scales proportionally from the original 700x460 design to
#     whatever exact resolution is detected at runtime.
#   - Cover art decoding now requests the *real* "cover" widget size
#     (self["cover"].instance.size()) instead of a hardcoded 700x460,
#     and uses AVSwitch().getFramebufferScale() for setPara()'s aspect
#     ratio parameters instead of a hardcoded (1, 1) -- this exact
#     setPara() tuple shape and scale_mode=1 come from a
#     confirmed-working reference implementation (YampMusicPlayer's
#     YampCoverArtPixmap / OpenPli MediaPlayer's MediaPixmap, both
#     checked per user request) rather than a guess.
#
# 2026-07-17  Build 0005 (device test round 6)
#   - Fullscreen window confirmed fixed (default background no longer
#     visible at all). Cover art layout redesigned per user feedback
#     and modelled directly on YampMusicPlayer's own FHD skin
#     (plugin/skins/fhd/Yamp.xml, checked per user request): "cover"
#     is now a modest 160x160 corner square (design coordinates,
#     proportional to YAMP's own 230x230-on-1920x1080 coverArt
#     widget) instead of a full-window background, positioned so no
#     text widget overlaps it. Text moved into its own column to the
#     right of the cover; progress bar thinned from 20px to 14px tall
#     (design coordinates) to match YAMP's slim 12px-on-1080 bar.
#
# 2026-07-19  Build 0006
#   - Theme colors/font family now come from SkinManager instead of
#     being hardcoded (SKIN_MANAGER_SPEC.md / THEME_SPEC.md).
#   - Artist/Album ("meta") and Title ("media") now prefer real tag
#     metadata (PlaybackController.getMetadata()) over the "Unknown"
#     placeholders, falling back to them when no metadata is
#     available. Artwork resolution now also checks embedded artwork
#     first (see _updateCoverArt()).
#
# 2026-07-19  Build 0006 (device test round 1)
#   - Progress bar's unfilled portion had no explicit backgroundColor
#     and let the fullscreen artwork show through -- given an opaque
#     backgroundColor from the theme's "accent" color.
#   - EXIT now stops playback first (if active) and only closes on a
#     second press with nothing playing, matching common media player
#     convention.
#   - Title priority fixed: MainScreen's own "media" label was always
#     showing the filename even when a real tag Title existed
#     (PlaybackInfoScreen already used the tag correctly) -- added
#     _formatTitle() so MainScreen follows the same priority rule.
#
# 2026-07-19  Build 0006 (device test round 2)
#   - play() now clears cached position/duration for the previous
#     track immediately, instead of leaving them until the next
#     tick() call -- confirmed on a real device: switching tracks
#     briefly showed the OLD track's elapsed/duration/progress
#     (e.g. "01:35 / 02:49" moments after starting a fresh track that
#     was actually at 10s).
#   - Every text field is now tall enough for two lines, not one (see
#     _buildSkin()) -- a real device screenshot showed long filenames/
#     status text clipped after one line with no way to see the rest.
#
# 2026-07-19  Build 0006 (device test round 3)
#   - Now stops whatever's playing (typically live TV) immediately on
#     open, via PlaybackController.stopPreviousServiceNow(), instead
#     of waiting until the first track is played -- requested after a
#     real device test.
#   - FASTFORWARD/REWIND's seek step is now read from
#     playback.seek_step_seconds (Settings) instead of the fixed
#     SEEK_STEP_LONG constant; default changed 30s -> 60s per that
#     request.
#
# 2026-07-19  Build 0006 (device test round 4)
#   - Seek step default reconsidered back to 30s (was briefly 60s in
#     round 3); SEEK_STEP_LONG fallback constant kept in sync.
#
# 2026-07-19  Build 0007
#   - Now stops whatever's playing (typically live TV) immediately on
#     open via stopPreviousServiceNow() (carried over from Build 0006
#     device test round 3, unchanged).
#   - Added Internet Radio station navigation: while playing a stream
#     (PlaybackController.isPlayingStream()), LEFT/RIGHT switch
#     between the favorites list and the history list, UP/DOWN step
#     to the previous/next station -- local file seeking is completely
#     unaffected, since a playback session is always either a stream
#     or a local file. Added playRadioStation()/_switchRadioList()/
#     _radioStationStep()/_playRadioListEntry().
#
# 2026-07-24  Build 0007 (device test round 2)
#   - INFO now toggles between two views ("seek", the existing
#     default, and "favorites") instead of opening PlaybackInfoScreen
#     directly -- PlaybackInfoScreen remains reachable from Main Menu.
#     Favorites view: the top label shows the current folder/playlist
#     name (local) or favorites/history list name (radio) instead of
#     the app version string; the remaining-time position shows
#     "N/M" (queue/list position) instead of a duration. Requested
#     after real device testing.
#   - Added RADIO key (compatibility.getRadioKeyActionNames(),
#     candidates not yet confirmed against a real device) to toggle
#     between the last-played local file and the last-played Internet
#     Radio station.
#
# 2026-07-24  Build 0007 (device test round 3)
#   - Radio favicon used as cover art for streams when available
#     (InternetRadioManager.downloadFavicon()), before falling back to
#     default artwork.
#   - Radio list cycling (LEFT/RIGHT) now cycles through every
#     favorite list the user has created, plus history -- was
#     previously a hard-coded favorites/history binary toggle. Also
#     fixed _refreshRadioList() passing no list name to getFavorites()
#     (always resolved to "General" regardless of _radio_list_name).
#   - Local file playlist cycling added: LEFT/RIGHT cycle through
#     every stored PlaylistManager playlist and UP/DOWN step tracks
#     within it, mirroring radio's list/station navigation, while in
#     favorites view. Top label shows the active playlist name;
#     cleared when playback starts from BrowserScreen (folder-based,
#     not playlist-based).
#   - radioPressed() refined: pressing RADIO while already playing a
#     stream now opens BrowserScreen (previously silently resumed the
#     last local file) -- "Kun radiotilassa painaa radio-nappia, niin
#     voisi aueta browser." Removed the now-unread
#     _last_local_file tracking this replaced.
#
# 2026-07-24  Build 0007 (device test round 6)
#   - INFO handling now uses compatibility.getInfoKeyActionNames()
#     instead of a hardcoded "info"/"showEventInfo" pair: OpenATV on a
#     VU+ remote has no physical INFO button at all -- EPG substitutes
#     for it, generating KEY_EPG rather than KEY_INFO, resolving (per
#     a device log's static context dump) to action
#     "showEventInfoPlugin" via the "InfobarEPGActions" context, which
#     no screen previously included.
#
# 2026-07-25  Build 0007 (device test round 8)
#   - OK on an empty MainScreen (nothing playing) now asks which
#     source to open (Internet Radio/Local Music/Playlists) instead of
#     always going straight to BrowserScreen.
#   - Choosing Internet Radio switches to favorites view and resumes
#     the last history station, falling back to the "General"
#     favorite list's first station, falling back to opening
#     RadioBrowserScreen to search.
#
# 2026-07-26  Build 0007 (device test round 10)
#   - Replaced every pure-black (#000000) background default with a
#     near-black grey (#0A0A0A) -- requested per user hypothesis after
#     device testing showed the box's own video/background still
#     bleeding through wherever a screen's background was pure black,
#     even with backgroundColor/transparent set correctly (round 9).
#     Pure black (RGB 0,0,0) is a well-known chroma-key value on many
#     DVB/Enigma2 receivers, where the OSD plane treats exact black as
#     "show the video plane instead" rather than painting a solid
#     black pixel; #0A0A0A is visually indistinguishable from black
#     but numerically avoids the exact-match key.
#
# 2026-07-26  Build 0007 (device test round 11)
#   - Round 10's near-black fix (#0A0A0A) still didn't stop the box's
#     own video/background showing through, confirmed by a device
#     screenshot (Main Menu). The user provided the real cause and the
#     device's own skin.xml as evidence: Enigma2 skin colours are
#     8-digit "#AARRGGBB", and a bare 6-digit "#RRGGBB" value leaves
#     the alpha channel to be read unpredictably rather than reliably
#     opaque -- this device's own skin.xml defines "black" as
#     "#00000000", not "#000000". background_color (and any other
#     colour used as a backgroundColor attribute) is now passed
#     through skin.to_opaque_skin_color(), which prepends an explicit
#     "00" (opaque, in Enigma2's inverted alpha convention) alpha
#     byte -- foregroundColor/text is untouched, since that isn't
#     where this failure mode occurs.
#
# 2026-07-27  Build 0007 (device test round 12)
#   - Round 11's fix still didn't stop the video/background bleeding
#     through. The user found, empirically, that a WHITE background
#     reliably avoids the issue where gray/near-black backgrounds
#     don't. Added a new "header_background" widget spanning the top
#     text area (version/cover/media/meta/status, down to just above
#     the progress bar) with an opaque white background -- previously
#     this whole area had no widget-level background at all, relying
#     entirely on the screen's own (gray) background. elapsed/
#     remaining/queueposition/hint each got their own explicit white
#     background too. The screen's own edges keep the theme's
#     background colour.
#
# 2026-07-28  Build 0007 (device test round 13)
#   - Fixed a real skin error confirmed by device logs across OpenATV,
#     OpenViX and OpenBH: round 12's new "header_background" widget
#     was added to the generated skin XML but never registered as a
#     Python-side component (self["header_background"] = ...) --
#     Enigma2 requires both; the skin XML alone doesn't create a
#     widget. Every device log showed "Component with name
#     'header_background' was not found in skin of screen" for this
#     exact reason. This didn't visibly break the screen (Enigma2
#     skips the one widget it can't construct and continues), but is
#     a real defect, not just a harmless warning. Added the missing
#     self["header_background"] = Label("") registration.
#
# 2026-07-28  Build 0008
#   - Added HELP key handling: opens HelpScreen with this screen's own
#     context-sensitive help document via HelpManager.getHelp(). HELP
#     key action names are PROVISIONAL/unverified on real hardware --
#     see compatibility.py's HELP_KEY_ACTIONS.
#   - Added the lower-right information panel (BUILD_0008_PLAN.md
#     "MainScreen Information Views"): TEXT cycles Lyrics -> Metadata
#     -> Codec Information -> Lyrics... Lyrics come from the new
#     LyricsManager (synchronized .lrc lines tracked against elapsed
#     time when available). TEXT key action names are also
#     PROVISIONAL/unverified.
#   - Added the lower-left Previous/Next queue preview
#     (BUILD_0008_PLAN.md "Previous / Next Preview"): shows the
#     adjacent PlaybackQueue item for local files (new
#     PlaybackController.getAdjacentFiles()) or the adjacent station
#     in the current radio list for Internet Radio.
#   - Added openMusicLibraryScreen() and wired "music_library" into
#     both the Main Menu callback and the startup chooser (OK with
#     nothing playing).
#
# 2026-08-01  Build 0008 (device test round 6)
#   - _seek() now silently ignores the dedicated seek keys while an
#     Internet Radio stream is playing, instead of showing "Seek
#     failed" -- a device log showed this reaching PlaybackController
#     while streaming, which isn't a failure from the user's point of
#     view, just a key that doesn't apply (LEFT/RIGHT already treats
#     streaming differently for the same reason).
#
# 2026-08-01  Build 0008 (device test round 7)
#   - "remaining" always shows actual time remaining now. Build 0007's
#     favorites-view special case (showing the track's position within
#     the current list here instead, e.g. "7/14") was removed per user
#     feedback: the queueposition widget below already shows this,
#     making it here redundant.
#
# 2026-08-01  Build 0008 (device test round 8)
#   - Fixed a real bug confirmed by a device log: on this remote,
#     KEY_INFO's "Break" (release) event fired infoPressed() a second
#     time, ~230ms after "Make" (press) already had, flipping
#     _view_mode right back before the user could see the other view
#     settle -- "vaihtuu kappaleen nimi näkyviin sen aikaa kun painaa
#     epg-nappia" (changes to show the track name for as long as the
#     button is held, then reverts on release) described this exactly.
#     Added a general _isDebounced() guard rather than trying to
#     detect and special-case specific remote control models -- the
#     same technique applies to any other toggle-style handler that
#     turns out to need it later, on this or any other remote.
#
# 2026-08-01  Build 0008 (device test round 9)
#   - _seek() no longer calls PlaybackController.tick() after a
#     successful seek. A device log showed this re-querying GStreamer
#     immediately after seekTo(), catching it still mid-flush from
#     that same seek and transiently returning position 0 -- silently
#     accepted (the sanity check only rejected readings too HIGH, not
#     too low) and overwriting the correct position
#     seekForward()/seekBackward() had just set. Visible as a SECOND
#     seek right after a first one computing its target from "current:
#     0s" instead of the real position. PlaybackController already
#     knows the correct position after a successful seek without
#     asking GStreamer again immediately.
#   - _formatLyricsPanel() now shows a scrolling window of lines
#     (LyricsManager.getScrollWindow()) instead of a single line or
#     the raw, unmoving lyrics block -- see lyrics_manager.py's own
#     change history for the full reasoning and the real report this
#     fixes.
#
# 2026-08-03  Build 0009 (device test round 1)
#   - Fixed a real, confirmed startup crash: two of the new "MainScreen
#     2.0" skin's XML comments used a double hyphen ("--") as prose
#     punctuation -- the same dash style used throughout this
#     project's own Python comments/docstrings, but XML forbids "--"
#     ANYWHERE inside a <!-- --> comment except at the closing "-->"
#     itself. A device log showed this raised
#     xml.etree.ElementTree.ParseError ("not well-formed (invalid
#     token)") the moment MainScreen tried to open, crashing the
#     whole plugin before anything else could run. Fixed both
#     comments (replaced "--" with ","/":" instead); verified by
#     actually parsing the generated skin string with
#     xml.etree.ElementTree (the same parser Enigma2's own skin.py
#     uses), not just checking Python's own syntax -- a Python
#     f-string with malformed XML inside it compiles and runs fine
#     from Python's point of view, so py_compile alone could never
#     have caught this. Also parsed every other Screen's own
#     _buildSkin() output the same way as a precaution; all nine of
#     the others were already valid.
# ------------------------------------------------------------------------------

from __future__ import annotations

import os
import time

from Components.ActionMap import ActionMap, HelpableActionMap
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.ProgressBar import ProgressBar
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

from Components.AVSwitch import AVSwitch
from enigma import ePicLoad, eTimer, getDesktop, gFont

from .browserscreen import BrowserScreen
from .compatibility import compatibility
from .enigma_skin import skin_adapter
from . import finland_radio_epg_registry
from .guide_manager import guide_manager
from .coverart_fullscreen_screen import CoverArtFullscreenScreen
from .information_panel import DEFAULT_VISIBLE_LINES, InformationPanel
from .lyrics_fullscreen_screen import LyricsFullscreenScreen
from .lyrics_manager import lyrics_manager
from .epg_manager import epg_manager
from .guide_screen import GuideScreen
from .config import config_manager
from .diagnostics import logStartupDiagnostics
from .internetradio_manager import internetradio_manager
from .browserscreen import _defaultPlayPlaylistName
from .playlist_manager import playlist_manager
from .podcast_manager import podcast_manager
from .recording_manager import recording_manager
from .song_identifier import song_identifier, song_submitter
from . import background_tasks
from .localization import _
from .logger import logger
from .musiclibraryscreen import MusicLibraryScreen
from .podcastscreen import PodcastScreen
from .paths import BUTTON_ICON_PATH, CACHE_PATH, RESOURCE_PATH
from .playback_controller import PlaybackController
from .playlistscreen import PlaylistScreen
from .radiobrowserscreen import RadioBrowserScreen
from .settingsscreen import SettingsScreen
from .skin import (
    resolve_skin_asset_path,
    skin_manager,
    to_opaque_skin_color,
)
from .statusbar import StatusBar
from .systeminfo import systeminfo
from .version import get_short_version, get_version_string

DEFAULT_ARTWORK_PATH = os.path.join(RESOURCE_PATH, "icons", "default_artwork.png")

# Build 0009, device test round 2 -- _updateCoverArt(None) now means
# "definitely no media, show default artwork" (see that method's own
# docstring), so _cover_file's initial value can no longer be None
# too, or the very first such call would short-circuit on "filename
# == self._cover_file" (None == None) and never run at all -- exactly
# the bug the user reported ("nyt on aloituksessa tyhja").
_COVER_ART_NOT_YET_CHECKED = object()

# Device test round 64 -- background-image variant/tier system,
# replacing the round-49/50 hardcoded "light"/"hd" path. Colours are
# MusicLibraryScreen's own exact header palette (round 51 already
# matched these for the light theme; the dark values are the same
# ones sampled for MusicLibraryScreen's own dark theme, round 47/48).
# This dict only covers what MainScreen's own background image
# generation needs -- text-widget colours below reuse the same keys
# directly rather than duplicating a second, separate colour set.
MAINSCREEN_SKIN_VARIANTS = ("light", "dark", "test_skin", "vintage_radio", "jukebox")

MAINSCREEN_DEFAULT_SKIN_VARIANT = "light"

MAINSCREEN_SKIN_PALETTES = {
    "light": {
        "panel_background_color": "#F9F9F9",
        "panel_text_color": "#1A1A1A",
        "header_inactive_fg": "#1E2334",
        "header_active_fg": "#036DFA",
        # Round 126: same literal value as SettingsScreen's own
        # "light" hint_fg (settingsscreen.py) -- reusing it rather
        # than inventing a new one keeps the new hint bar visually
        # consistent with every other screen that already has one.
        "hint_fg": "#036DFA",
    },
    "dark": {
        "panel_background_color": "#1C202B",
        "panel_text_color": "#F0F0F0",
        "header_inactive_fg": "#F0F0F0",
        "header_active_fg": "#FFFFFF",
        # Round 126: same literal value as SettingsScreen's own
        # "dark" hint_fg.
        "hint_fg": "#F0F0F0",
    },
}

# Round 112, per direct request (a real device crash: KeyError
# 'test_skin' -- round 110 added "test_skin" to this screen's own
# SKIN_VARIANTS whitelist, letting it become the active variant,
# but never added a matching entry HERE, in the separate dict that
# actually supplies its colour palette) -- test_skin starts out
# visually identical to Dark (matches its own bundled template,
# which starts as an exact copy of Dark's PNGs too), and stays in
# sync with any future change to Dark's own palette automatically,
# since this is a reference to the same dict, not a copy of it.

MAINSCREEN_SKIN_PALETTES["test_skin"] = {
    # 1.5.005: Test Skin now carries the "jukebox" design (cream panels in a chrome/neon jukebox
    # frame): dark text on the panels, neon-blue branding and clock, blue hint text. (The earlier
    # amber vintage-radio values live on, unchanged, in the "vintage_radio" palette below.)
    "panel_background_color": "#FF000000",
    "panel_text_color": "#1A1208",
    "header_inactive_fg": "#1A1208",
    "header_active_fg": "#4FB4FF",
    "hint_fg": "#0B4BB5",
}

# Round 155, per direct request: a genuinely independent copy of
# test_skin's own palette above, not a reference to the same dict --
# editing one from here on has no effect on the other. Frozen at the
# same values since this is the same vintage-radio look at the moment
# it graduated from an experimental Test Skin into its own named,
# permanent choice.
MAINSCREEN_SKIN_PALETTES["vintage_radio"] = {
    "panel_background_color": "#FF000000",
    "panel_text_color": "#E8A24C",
    "header_inactive_fg": "#C08A45",
    "header_active_fg": "#FFC978",
    "hint_fg": "#FFC978",
}

MAINSCREEN_SKIN_PALETTES["jukebox"] = dict(MAINSCREEN_SKIN_PALETTES["test_skin"])  # 1.5.008: independent copy of the Test Skin palette

# Round 208, per direct request ("kun molemmat toimii, niin voidaan
# poistaa system skin" -- once Light's and Dark's own two-row hint
# bar, adopted from system_skin in rounds 204-207, were both confirmed
# working on a real device): system_skin itself is removed here --
# its former palette entry (a genuinely independent copy of Light's
# own, not a reference) used to live at this point in the file.
# _resolveMainScreenSkinVariant()'s own existing fallback (below)
# already sends anyone whose saved appearance.skin is still literally
# "system_skin" from an older build straight to Light automatically,
# the moment it's no longer a recognised value in
# MAINSCREEN_SKIN_VARIANTS -- no separate migration step needed.


def _resolveMainScreenSkinVariant() -> str:

    variant = config_manager.get("appearance.skin", MAINSCREEN_DEFAULT_SKIN_VARIANT)

    if variant not in MAINSCREEN_SKIN_VARIANTS:
        return MAINSCREEN_DEFAULT_SKIN_VARIANT

    return variant


def _resolveMainScreenResolutionTier(screen_width: int) -> str:

    return "hd" if screen_width >= 1000 else "sd"


class MainScreen(Screen, HelpableScreen):
    """
    MediaPlayer3 primary application window.

    Round 130, per direct request (a pilot for the programmer-
    feedback review's own item #1 -- Enigma2's native per-screen
    HELP guide, tried here on MainScreen first before any wider
    rollout): mixes in HelpableScreen so this screen's own
    HelpableActionMap (see __init__) can register its actions/help
    text with Enigma2's own Screens.HelpMenu.HelpMenu, the same
    remote-control button guide every other Enigma2 screen already
    uses. See __init__'s own comment for the multi-context support
    this relies on, and its fallback if that support isn't present
    on a given image.
    """

    SPECIFICATION_VERSION = "0.5"
    ARCHITECTURE_VERSION = "0.3"

    # Seek step sizes in seconds. LEFT/RIGHT use the fixed short step;
    # FASTFORWARD/REWIND (and their candidate action names) use the
    # long step, which is configurable (playback.seek_step_seconds,
    # Build 0006 device test round 3) -- SEEK_STEP_LONG below is only
    # the fallback default if that config value is ever unavailable.
    SEEK_STEP_SHORT = 10
    SEEK_STEP_LONG = 30

    # Cover art candidate filenames, checked case-insensitively in the
    # current track's directory (requested after a real device test;
    # see docs/Claude_notes_build0005.txt). This is plain Enigma2
    # Pixmap/image loading -- unrelated to the GStreamer playback
    # backend, so it works regardless of which backend plays the audio.
    COVER_ART_FILENAMES = ("cover.jpg", "cover.png", "folder.jpg", "folder.png")

    # Design resolution the skin coordinates below are authored for;
    # _buildSkin() scales every coordinate and font size to whatever
    # the real desktop resolution turns out to be at runtime.
    #
    # Device test round 50 -- changed from 700x520 to 1808x1024,
    # matching the new background images' own native pixel size
    # (same reasoning as MusicLibraryScreen's own round 39: every
    # widget position below can now be taken directly from the same
    # pixel measurements used to build those images, with zero unit-
    # conversion arithmetic to get wrong). Round 49 deliberately kept
    # the old 700x520 to avoid touching any existing widget while
    # only validating the background-image mechanism itself; this
    # round's changes touch nearly every widget's position anyway
    # (per the user's own layout feedback), so there's no longer a
    # reason to keep the mismatched design space.
    #
    # Round 203, per direct report/screenshot: a thin light-coloured
    # band was visible along the screen's own edges, especially on
    # dark themes. Root cause: mainscreen_player_active.png/
    # mainscreen_info_active.png's own native pixel size (1808x1024,
    # aspect 1.7656) was never actually 16:9 (1.7778) -- unlike every
    # OTHER screen's own background images (1672x941, aspect 1.7768,
    # within 0.06% of 16:9 and so never visibly off), it was 0.68% off,
    # nearly an order of magnitude worse. _decodeBackgroundImage()'s
    # own setPara() call (scale_mode=1, aspect-ratio-preserving --
    # confirmed against a real working reference implementation back
    # in Build 0005 device test round 5, see this file's own comment
    # there, and left untouched here rather than guessed at) fits the
    # image inside the real screen's own box WITHOUT distorting it,
    # so on a real 16:9 screen this mismatch left a real, visible
    # pillarbox gap on one axis -- exactly the reported band. Fixed at
    # the source instead of by guessing at scale_mode semantics: every
    # mainscreen_player_active.png/mainscreen_info_active.png (all 5
    # skin variants, hd+sd, 20 files) was resized to a true 16:9
    # height (1808x1017 for hd, 1084x610 for sd -- see docs/
    # Claude_notes_build0010.txt's own round 203 entry for the resize
    # script/verification) instead of stretched live, so every icon
    # and rounded corner baked into these images stays exactly as
    # round-shaped as it already was, not skewed into a very slightly
    # flattened ellipse. DESIGN_HEIGHT below is updated to match
    # (1017, not 1024) so the OTHER, Python-drawn widgets positioned
    # against this same design space keep lining up with the
    # background image's own now-corrected content -- both now share
    # the exact same 16:9 aspect ratio, so ePicLoad's own aspect-
    # preserving fit needs no padding on a real 16:9 screen any more.
    DESIGN_WIDTH = 1808
    DESIGN_HEIGHT = 1017

    # Round 93, per direct request: fixed per-row heights/font sizes/
    # boldness for the Lyrics page's own multi-widget display, one
    # entry per visible line -- replaces the single "info_content"
    # Label for Lyrics specifically (every other Information sub-page
    # keeps using info_content unchanged). The "current" line always
    # lands on the middle row (LYRICS_CURRENT_ROW_INDEX below) because
    # LyricsManager.getScrollWindowData()'s own window is now padded
    # rather than shifted near the start/end of a song (see that
    # method's own docstring) -- so a FIXED row can be permanently
    # styled bigger/bold at skin-build time instead of needing to
    # move which widget is "the big one" every refresh. Sized to fit
    # comfortably within info_content's own box height (428 design
    # units): 10 normal rows (28) + 2 bigger prev/next rows (34) + 1
    # biggest/bold current row (44) = 392, leaving headroom (learned
    # from GuideScreen's own round-81 lesson: leave real margin rather
    # than filling the box exactly).
    LYRICS_WINDOW_ROWS = (
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
        (34, 24, False),
        (44, 30, True),
        (34, 24, False),
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
        (28, 20, False),
    )

    LYRICS_CURRENT_ROW_INDEX = 6

    def _buildSkin(self, width: int, height: int) -> str:
        """
        Build MainScreen's skin for an exact `width` x `height`
        window, scaling every coordinate and font size from the
        700x520 design resolution above.

        MainScreen is sized to the full desktop (position 0,0,
        size = getDesktop(0).size()) rather than a fixed small window,
        so the box's own background never shows through around the
        window edges (confirmed fixed on a real device -- see
        docs/Claude_notes_build0005.txt).

        Build 0009 -- MAINSCREEN_SPEC.md's "MainScreen 2.0": three
        primary areas instead of Build 0008's fixed header + Lyrics/
        Metadata/Codec cycle:

            Album Art | Artist - Album / Song   (top, compact)
            Playlist  | Information              (middle, most of
                                                    the screen -- the
                                                    Information Panel
                                                    now gets
                                                    "significantly
                                                    more vertical
                                                    space",
                                                    MAINSCREEN_SPEC.md)
            Progress Bar                         (bottom)

        Only one of the three panels (Player/Playlist/Information) is
        active at a time (selected via EPG/INFO, replacing Build
        0008's TEXT-based info-view cycling entirely --
        MAINSCREEN_SPEC.md "Remote Control": "The TEXT button is no
        longer used"). The active panel's own title widget
        (player_title/playlist_title/info_title) is drawn in the
        skin's "highlight" colour; the other two stay in the normal
        panel text colour -- MainScreen's Python side is responsible
        for actually swapping `foregroundColor` per refresh, this
        skin only establishes the three distinct title widgets that
        makes that possible.

        The old fixed "MediaPlayer3 x.y.z" banner and the keyboard-
        shortcut hint footer are both dropped in this layout -- the
        version now lives in the screen's own `title` attribute
        instead of a full-width on-screen banner, and HELP now opens
        real, context-sensitive documentation per active panel
        instead of a permanently-visible hint line
        (MAINSCREEN_SPEC.md "Help Integration"), freeing up the
        vertical space the Information Panel needed.

        Build 0006 -- colors and font family come from SkinManager's
        current theme/skin instead of being hardcoded, so switching
        theme in Settings changes MainScreen's appearance without a
        restart (MainScreen re-applies its skin on every open).
        """

        sx = width / MainScreen.DESIGN_WIDTH
        sy = height / MainScreen.DESIGN_HEIGHT

        # Device test round 64 -- resolved once here and stored on
        # self so _decodeBackgroundImage() picks the matching image
        # set, matching every other converted screen's own pattern.
        self._skin_variant = _resolveMainScreenSkinVariant()

        palette = MAINSCREEN_SKIN_PALETTES[self._skin_variant]

        background_color = to_opaque_skin_color(skin_manager.getColor("background", "#0A0A0A"))
        # Round 113: test_skin deliberately wants a TRANSPARENT panel
        # background (so the vintage-radio artwork shows through every
        # text widget), but to_opaque_skin_color() exists precisely to
        # force alpha to "00" (opaque) -- so its own palette value is
        # passed straight through instead, bypassing that conversion.
        # Every other variant keeps the existing behaviour exactly.
        if self._skin_variant in ("test_skin", "vintage_radio", "jukebox"):

            panel_background_color = palette["panel_background_color"]

        else:

            panel_background_color = to_opaque_skin_color(palette["panel_background_color"])

        panel_text_color = palette["panel_text_color"]

        # Round 114, per direct request (a real device PHOTO -- not a
        # screenshot, which looked correct -- showed the live TV/last
        # channel behind every text widget instead of this screen's
        # own background image): round 113's own "#FF000000" fix used
        # backgroundColor's own alpha channel, which on this receiver
        # punches straight through the whole OSD compositing stack to
        # the video plane underneath -- not a same-window alpha blend
        # against sibling GUI elements the way backgroundColor alpha
        # behaves on, say, a desktop UI toolkit. A screenshot tool that
        # captures the OSD layer alone can't show this at all, which
        # is exactly why it looked fine there. `transparent="1"` is a
        # different, WIDGET-level mechanism -- already used elsewhere
        # in this exact skin (player_title/app_branding/clock/
        # playlist_title/info_title) and confirmed working correctly
        # on real devices -- that leaves the GUI's own background
        # (this screen's own image) showing through instead of
        # punching to video. Every widget that used panel_background_
        # color now gets `transparent="1"` for test_skin instead of a
        # colour value; Light/Dark keep their own real backgroundColor
        # exactly as before (both already confirmed correct on real
        # devices, untouched by this change).
        if self._skin_variant in ("test_skin", "vintage_radio", "jukebox"):

            panel_background_attr = 'transparent="1"'

        else:

            panel_background_attr = f'backgroundColor="{panel_background_color}"'

        # Round 115, per direct request ("kokeile vielä saako
        # elementit sovitettua tälle taustakuvalle" -- a specific
        # reference image): the two lower panels are narrower under
        # test_skin, leaving the reference image's own vacuum-tube and
        # knob illustrations in the side margins actually visible
        # instead of covered by the panel widgets, confirmed by
        # overlaying the exact rects on the actual reference image
        # before writing any of this in. Both panels keep the same
        # centre gap (877 to 931) as Light/Dark; only their OUTER
        # edges move inward. Light/Dark keep their own existing
        # numbers exactly.
        if self._skin_variant in ("test_skin", "vintage_radio", "jukebox"):

            pl_title_rect, pl_list_rect = (252, 490, 610, 64), (200, 560, 677, 428)
            in_title_rect, in_content_rect = (946, 490, 610, 64), (931, 560, 677, 428)

        else:

            # Round 126, per direct request/feedback.txt ("there is no
            # button bar" -- confirmed true, MainScreen had zero
            # hint_text widgets while every other screen has one):
            # panel height reduced (428 -> 330, 98px) to make genuine
            # room for a reserved hint-bar footer at the bottom of the
            # background image itself, matching Settings/Browser/etc.'s
            # own existing convention exactly. test_skin's own
            # pl_list_rect/in_content_rect (set below, in the other
            # branch) are unaffected -- it has no hint bar of its own
            # yet, a separate, not-yet-scoped follow-up.
            # Round 127, per direct request (a photo showed the
            # progress bar's own slider handle sitting right on a
            # visible seam): confirmed by sampling the actual
            # background image's pixels that round 126's own erase-
            # and-redraw had removed the original middle status card
            # (elapsed/progress/remaining's own dedicated background)
            # entirely, leaving those widgets exposed over the gap
            # between the two lower panels where the image crosses the
            # screen's horizontal centre. Per the direct request
            # itself ("progressbar mahtuu ylimpaan laatikkoon" -- the
            # progress bar should FIT INSIDE the top box), the fix
            # widens the top card to include the whole elapsed/
            # progress/remaining row instead of restoring a separate
            # middle card -- one card, not two. Playlist/Information
            # titles also nudge up (490 -> 475) per the same request,
            # giving the lower panels' own card a little more headroom
            # below the widened top card.
            # Round 128, per direct request ("Ehkä siinä sittenkin
            # voisi olla keskimmainen tilastokortti takaisin" -- the
            # separate middle status card, restored using the
            # user's own attached original background images as the
            # true source, showed it was never actually necessary to
            # remove: round 127's "one wide top card" fix worked, but
            # this restores the original three-card look instead,
            # per this direct preference). Title y reverts to the
            # original 490 (round 127's 475 was based on the
            # incorrect assumption the middle card was gone for
            # good -- with it restored, 475 would overlap the middle
            # card's own real bottom edge at 478). pl_list_rect's own
            # height raised from 330 to 400 -- carving out room for
            # the hint bar without repeating round 126's own mistake
            # of shrinking this box below the real 392px the
            # scrolling lyrics rows need (round 119 established this
            # exact number; 400 keeps the same 8px safety margin used
            # for test_skin since round 120), moved up (560 -> 534) to
            # fit within the tighter vertical budget this layout
            # needs now.
            # Round 129, per direct request: titles nudged up a
            # little further (490 -> 484), matching the lower panel's
            # own real card top exactly (484 -- round 128's own
            # measured value) so the text sits right at the top of
            # the header rather than floating above the card's own
            # visible boundary. Stays well clear of the middle card's
            # own real bottom edge (478).
            #
            # Round 206, per direct device-photo report ("Soittolista
            # ja Tiedot -tekstit voisi olla vähän ylempänä, että eivät
            # ole ihan otsikkoalueen alareunassa" -- the titles could
            # sit a bit higher, so they're not right at the header
            # area's own bottom edge): nudged up a further 4px (484 ->
            # 480) -- a small, conservative move, since round 129's own
            # 478 constraint (the middle status card's real bottom
            # edge) leaves only 6px of headroom here before a new
            # overlap would start.
            pl_title_rect, pl_list_rect = (88, 480, 774, 64), (36, 534, 841, 400)
            in_title_rect, in_content_rect = (983, 480, 774, 64), (931, 534, 841, 400)

        # Round 113, per direct request ("Ylärivin tekstit vähän
        # alemmaksi"): the header row (Player title / MediaPlayer3
        # branding / clock) sits a little lower under test_skin, so it
        # lands inside the vintage-radio background's own top bezel
        # band instead of crowding its very top edge. Light/Dark keep
        # their own existing 18 exactly -- their background images
        # have a different top-edge geometry, and both are already
        # confirmed correct on a real device.
        header_y = 40 if self._skin_variant in ("test_skin", "vintage_radio", "jukebox") else 18

        # Round 143, per direct request/device confirmation: paired
        # with mainscreen.py's own __init__ setting a matching smaller
        # visible_lines for test_skin's own TXT-format lyrics (6, vs
        # the shared default 14) -- both numbers computed together (6
        # lines * ~44px each, this font size's own approximate line
        # height, ≈ 266px, comfortably inside test_skin's own 293px
        # info_content box) rather than picked independently. Bigger
        # than Light/Dark's own 28, per the direct request for a more
        # legible font once fewer lines need to fit -- untested against
        # Enigma2's own real line-height metrics for this font/size
        # combination, so worth confirming on the next device test
        # rather than assumed exact.
        info_content_font_size = 32 if self._skin_variant in ("test_skin", "vintage_radio", "jukebox") else 28

        # Round 116, per direct request (fine-tuning against the
        # vintage-radio reference image, now that the tube/knob
        # artwork is actually visible per round 115): several more
        # elements shift position for test_skin only. Each is a
        # small, independent nudge -- none change Light/Dark, whose
        # own numbers stay exactly as literals below.
        if self._skin_variant in ("test_skin", "vintage_radio", "jukebox"):

            # Round 118, per direct request (another photo): meta
            # (artist/album) and status ("Playing: ...") both move
            # right to align with media's own left edge; media itself
            # moves up, clearing the background image's own horizontal
            # line at y~264 (found by sampling the actual reference
            # image's pixels, not guessed) entirely instead of
            # crossing through it; cover moves right a little more;
            # the progress bar narrows further; the lyrics box's own
            # bottom edge comes up more still (280 -> 220).
            # Round 119, per direct request: cover moves right
            # further; progress bar moves down 5px so its own top
            # edge lines up with the background image's own trough
            # (sampled directly from the image's pixels: a sharp drop
            # to near-black starting at y=377); player_title/clock
            # both nudge further toward centre; player_title gets its
            # own conditional x for the first time (was always the
            # shared header_y-only literal 88).
            cover_rect = (140, 112, 210, 210)
            meta_rect = (402, 92, 1358, 140)
            media_rect = (402, 185, 1350, 45)
            status_rect = (402, 300, 1358, 32)
            elapsed_rect = (130, 388, 150, 35)
            remaining_rect = (1528, 388, 150, 35)
            progress_rect = (335, 377, 1150, 20)
            clock_rect = (1500, header_y, 170, 64)
            player_title_rect = (140, header_y, 894, 64)
            pl_list_rect = (220, 545, 677, 293)
            pl_title_rect = (pl_title_rect[0], 470, pl_title_rect[2], pl_title_rect[3])
            in_title_rect = (in_title_rect[0], 470, in_title_rect[2], in_title_rect[3])
            # Round 120, per direct request ("sanoitusten alareuna on
            # nyt liian alhaalla sekä soitettaessa että pysäytettynä"
            # -- the box is too low both while playing and while
            # stopped, i.e. this is about the box's own height/
            # position, not the earlier row-vs-box mismatch round 119
            # already fixed): the real 13-row window needs 392px at
            # Light/Dark's own row heights (MainScreen.LYRICS_WINDOW_
            # ROWS, unchanged), which round 119 confirmed correctly
            # already just barely fits in 400px starting at y=560 --
            # so making the box itself shorter without changing the
            # actual row heights would reopen round 119's own bug
            # (rows overflowing below the box again). Scaled the row
            # heights down for test_skin specifically instead (kept
            # as a local override here, not touching the shared
            # MainScreen.LYRICS_WINDOW_ROWS class constant Light/Dark
            # both still use unmodified) so the real total genuinely
            # shrinks, rather than just moving the box and hoping.
            #
            # Round 142, per direct request/device confirmation
            # ("sanoitukset ovat vierineet test skinillä liian
            # alhaalta" -- lyrics have scrolled too far down on
            # test_skin): round 141's own careful measurement of the
            # reference image found the panels' own real visual bottom
            # edge sits at y~838-840, well above the y=900 round 120's
            # own 340px box (starting at the previous y=560) actually
            # reaches -- this round 120 box was never re-checked
            # against that real boundary because round 120 itself
            # predates round 141's own measurement. Moved the content
            # start up to y=545 (a small 10px gap after the title's own
            # underline decoration at y=535, rather than round 120's
            # own more generous 26px gap) and scaled the row heights
            # down further so the real total (282px, computed below)
            # fits inside the genuinely available 293px (545 to the
            # real 838 boundary) with an 11px safety margin, matching
            # this project's own established margin convention (round
            # 119/120's own 8px, round 138's own multi-x safety ratio)
            # rather than filling the box exactly.
            # Round 148, per direct request ("txt-muotoisella on hyvä
            # että koko ruudussa näkyy enemmän rivejä" -- fullscreen
            # already shows plenty of rows for TXT and stays untouched;
            # this is specifically about the windowed 13-row display
            # above, which round 142's own fix made readable for LRC
            # -- LRC's own bigger "current" row tier already worked --
            # but left every row uniformly small for TXT, which has no
            # "current" row concept of its own to enlarge (see
            # _showLyricsWindow()'s own docstring: unsynchronized
            # lyrics are forced to the normal tier's size regardless of
            # each row's own baked-in tier -- 13 rows of the SAME small
            # size, all showing at once, however that specific size is
            # chosen). Reduced from 13 rows to 7, in the same
            # 3-normal/1-current/3-normal shape the original design
            # used, so each row can be genuinely bigger while still
            # fitting the real 293px budget (round 141's own measured
            # boundary) -- confirmed getScrollWindowData()'s own
            # window_size // 2 "current" placement (lyrics_manager.py)
            # naturally centers a 7-line window the same way it always
            # centered the 13-line one, so no other code needed to
            # change for this specific count. This changes LRC's own
            # display too (fewer lines visible, each bigger) -- an
            # accepted, likely welcome side effect rather than a
            # regression, since the request was to improve line
            # legibility generally, not LRC specifically.
            test_skin_lyrics_rows = (
                (36, 26, False), (36, 26, False), (36, 26, False),
                (52, 37, True),
                (36, 26, False), (36, 26, False), (36, 26, False),
            )
            in_content_rect = (in_content_rect[0], 545, in_content_rect[2], 293)
            # Round 118, per direct request ("ruskeansävyisen
            # taustavärin" for the playlist's own selected row):
            # selection_background_color (below) was computed but
            # never actually wired into any widget's own XML at all --
            # confirmed by grepping for it -- so playlist_list's own
            # selected-row colour was always just Enigma2's own
            # built-in default (the plain grey visible in the photo),
            # regardless of variant. Added as a genuinely new
            # attribute, but only for test_skin, to avoid changing
            # Light/Dark's own already-device-confirmed appearance by
            # introducing an attribute that was never there before.
            selection_attr = 'backgroundColorSelected="#C08A45" foregroundColorSelected="#2B1B08"'

        else:

            cover_rect = (46, 92, 210, 210)
            meta_rect = (290, 92, 1470, 140)
            media_rect = (332, 255, 1420, 45)
            status_rect = (290, 300, 1470, 32)
            elapsed_rect = (36, 365, 150, 35)
            remaining_rect = (1622, 365, 150, 35)
            progress_rect = (200, 372, 1408, 20)
            clock_rect = (1602, header_y, 170, 64)
            player_title_rect = (88, header_y, 894, 64)
            selection_attr = ""
            test_skin_lyrics_rows = None

        # 1.5.005/6: jukebox layout of the Test Skin (the Player title and the clock plate sit in the black corners, outside the arcs). Coordinates are read from the 1808x1024 design of the
        # background picture; jr() converts them to this screen's 1808x1017 design space.
        app_branding_rect = (604, header_y, 600, 64)
        banner_rect = (clock_rect[0] - 296, header_y, 292, 64)
        queue_rect = (36, 415, 1734, 35)
        clock_halign = "right"
        progress_fg_override = None

        if self._skin_variant in ("test_skin", "jukebox"):

            def jr(x, y, w, h):
                return (x, int(y * 1017 / 1024), w, int(h * 1017 / 1024))

            cover_rect = jr(274, 178, 210, 210)
            meta_rect = jr(520, 168, 1040, 100)
            media_rect = jr(520, 308, 1040, 52)
            status_rect = jr(520, 360, 1040, 34)
            elapsed_rect = jr(236, 436, 128, 40)
            remaining_rect = jr(1448, 436, 128, 40)
            progress_rect = jr(368, 434, 1086, 22)
            queue_rect = jr(368, 464, 1086, 32)
            clock_rect = jr(1642, 10, 144, 46)
            clock_halign = "center"
            player_title_rect = jr(24, 10, 170, 46)
            app_branding_rect = jr(640, 54, 518, 68)
            banner_rect = jr(1010, 168, 316, 40)
            pl_title_rect = jr(288, 534, 540, 44)
            in_title_rect = jr(1002, 534, 580, 44)
            pl_list_rect = jr(240, 586, 592, 268)
            in_content_rect = jr(962, 586, 606, 272)
            selection_attr = 'backgroundColorSelected="#4C270E" foregroundColorSelected="#FFE3B0"'  # 1.5.011: same dark selection bar as the other windows
            progress_fg_override = ("#1A1208", "#8E8E8E")

        selection_background_color = to_opaque_skin_color(skin_manager.getColor("selection_background", "#0056B3"))
        progress_color = skin_manager.getColor("progress", "#E6E6E6")
        progress_track_color = to_opaque_skin_color(skin_manager.getColor("accent", "#4C4449"))

        if progress_fg_override:

            progress_color, progress_track_color = progress_fg_override
        font_family = skin_manager.getFont("Regular")

        # Round 93, per direct request -- stashed so
        # _showLyricsWindow() can compute a runtime gFont() matching
        # exactly what got baked into the skin here, for the one case
        # that needs to change a lyrics_line_N widget's font *after*
        # skin-build time: forcing every row back to the normal tier
        # for unsynchronized (.txt/embedded) lyrics, where "fonttia ei
        # suurenneta kun ajoitus ei ole tiedossa" (the font isn't
        # enlarged when the timing isn't known) -- the skin itself can
        # only bake ONE fixed tier per row, so switching tiers between
        # a synchronized and an unsynchronized track needs a real
        # runtime font change, not just a text change.
        self._lyrics_font_family = font_family

        self._lyrics_font_scale = sx

        def rect(x, y, w, h):
            return f'position="{int(x * sx)},{int(y * sy)}" size="{int(w * sx)},{int(h * sy)}"'

        def font(size):
            return f'font="{font_family};{max(10, int(size * sx))}"'

        # Round 126, per direct request/feedback.txt ("there is no
        # button bar" -- confirmed true, MainScreen had zero
        # hint_text widgets while every other screen has one): the
        # reserved footer space freed up by pl_list_rect/
        # in_content_rect's own height reduction above is filled here
        # with MainScreen's own hint bar, matching every other
        # screen's existing convention (see settingsscreen.py's own
        # hint_text_* widgets) for the first time. Placed here,
        # rather than in the earlier per-variant block above, because
        # it needs rect() and font_family, both of which are only
        # defined from this point on in this method. Not yet designed
        # for test_skin (empty string there) -- its own lower panels
        # already end further up than Light/Dark's real panel bottom
        # edge, for a different reason (round 115 onward, leaving its
        # own reference image's tube/knob artwork visible), so it
        # doesn't have this same gap to fill; a separate, not-yet-
        # scoped follow-up.
        # Round 141, per direct request: test_skin's own hint bar,
        # matching Light/Dark's own round 126 addition. Placed over the
        # reference image's own speaker-grille area (y 858-936 design
        # units) rather than carving space out of the lower panels the
        # way round 126 did for Light/Dark -- test_skin's own lower
        # panels are part of the photographed background itself, not a
        # programmatically-drawn card, so there was no card height to
        # reduce. Coordinates measured directly from the reference
        # image (a labelled grid overlay confirmed the panels' own real
        # visual bottom edge at y~838-840, well above the ~988 the
        # existing pl_list_rect/in_content_rect actually extend to --
        # a separate, pre-existing mismatch noted to the user but not
        # attempted here, since it predates this round and the request
        # was specifically the hint bar). The footer bar image itself
        # (mainscreen_player_active.png/mainscreen_info_active.png,
        # both tiers) was regenerated to bake in a new rounded overlay
        # plate spanning x 140-1668, y 858-936, in the same dark-brown/
        # brass-trim style as the tube/knob artwork elsewhere in this
        # skin -- confirmed by direct visual review before finalizing
        # the exact rect, not assumed correct from the numbers alone.
        # Round 143, per direct request/device photos: reverted to the
        # plain reference image with no drawn overlay plate at all --
        # confirmed working directly from the user's own preserved
        # "before" copy of the background images (uploaded, now the
        # new resources/skins/test_skin_template/ source for both
        # tiers) rather than round 141/142's own opaque plate, which
        # this skin apparently reads better without. Text sits
        # directly on the photograph, transparent, the same way it
        # already does for Light/Dark. OK/MENU/HELP keep their own
        # round 142 positions (already clear of the badge); BLUE/
        # EPG-INFO/EXIT shifted right per the direct request.

        # Round 170, per direct request/device photo: system_skin's
        # own Soittolista/Tiedot panels were still using Light/Dark's
        # own full-height default (pl_list_rect/in_content_rect,
        # ending at y=934) despite round 169's own taller hint-bar
        # pill now starting at y=912 -- the two overlapped visibly,
        # the panel's own light-grey background painting over the
        # pill's own top edge. system_skin was never added to the
        # block above deliberately (it reuses Light's own cover/meta/
        # media/etc geometry exactly, none of which needed touching),
        # so this is a separate, narrowly-scoped override covering
        # only the one thing that actually needed to change here: the
        # same x/y/width Light already uses, just short enough to
        # clear the new pill (height 400 -> 378, ending at 912 exactly
        # rather than a few pixels short/over).
        # Round 205, per direct request ("Seuraavaksi voidaan
        # muuttaa mainscreenit molempiin. Light onnistuu suoraan
        # kopioinnilla, mutta dark taytyy muuttaa" -- extend round
        # 204's own light/dark adoption of system_skin's two-row
        # hint bar to MainScreen too, the one screen round 204
        # deliberately left out): light and dark now route into
        # this same override. Their own mainscreen_player_active.png/
        # mainscreen_info_active.png (both tiers) were regenerated
        # this round to match -- for light, a direct copy of
        # system_skin's own images (same palette, verified pixel-
        # identical); for dark, the content panel above was
        # shortened by the same amount (rows deleted from a
        # verified byte-identical flat run), and the existing
        # single pill's own baked-in icons were erased and its
        # flat interior grown back out to the same new height --
        # all using only Dark's own already-correct pill artwork
        # (border/shadow untouched), no cross-variant recolouring
        # needed.
        if self._skin_variant in ("light", "dark"):

            # Round 206, per direct device-photo report ("sisältöalue
            # menee vähän liian alas ja jää muutaman pikselin
            # korkuisena alueena näkyviin laatikoiden alapuolelle" --
            # the content area goes a bit too low, leaving a few-pixel
            # strip visible below the boxes): round 170's own 378 was
            # tuned against system_skin's OWN pill position at the
            # time (ending at 912, 8px past where the panel's own
            # background border/pill actually begins). Round 204/205's
            # own direct pixel measurement of the new Light/Dark/
            # system_skin two-row images found that boundary at 904
            # (hd) -- this box now ends at 534+368=902, 2px clear of
            # it, rather than 8px into it.
            pl_list_rect = (pl_list_rect[0], pl_list_rect[1], pl_list_rect[2], 368)
            in_content_rect = (in_content_rect[0], in_content_rect[1], in_content_rect[2], 368)

            # Round 195, per direct device report ("Mainscreenissa
            # sanoitukset ja sanoitusten taustaväli menee liian alas
            # laatikon ulkopuolelle" -- the lyrics and their own
            # background go too far down, outside the box): round 170's
            # own height cut (400 -> 378, just above) was only ever
            # checked against the pill's own top edge, never against
            # MainScreen.LYRICS_WINDOW_ROWS' own real total height
            # (392, per that constant's own round-119 comment) -- 392
            # doesn't fit inside 378 at all, a 14px overflow that was
            # always there, simply never visible until real lyrics
            # with real timing actually filled every row. Light/Dark's
            # own 400 has genuine room for 392 (the existing 8px
            # margin); system_skin's own shorter 378 never did. Rather
            # than resize the box again and reopen round 170's own
            # pill-collision fix, this scales the row heights down the
            # same way test_skin_lyrics_rows already does just below,
            # in the same 5-normal/prev/current/next/5-normal shape,
            # sized to fit comfortably inside 378 with a real margin
            # (364 total, a 14px margin, matching this project's own
            # established convention rather than filling the box
            # exactly).
            system_skin_lyrics_rows = (
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
                (32, 22, False),
                (40, 28, True),
                (32, 22, False),
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
                (26, 18, False),
            )

        else:

            system_skin_lyrics_rows = None

        # Round 209, per direct device-log report ("kun valitsee älä
        # näytä ylempää ohjeriviä, niin Vintage radio skinillä se
        # kuitenkin näkyy" -- turning the round 208 setting off still
        # left the text row showing under Vintage Radio): round 208's
        # own show_hint_text read only lived inside the light/dark
        # branch further below, so Vintage Radio's own separate hint-
        # bar branch (which, read closely, turns out to have the exact
        # same two-tier shape as light/dark's -- an OK/MENU/EPG-INFO/
        # HELP/EXIT text row at y=862 sitting above a genuinely
        # separate RED/GREEN/YELLOW/BLUE icon+label row at y~918-926,
        # not a single combined row as first assumed when the round
        # 208 config.py comment was written) never saw it at all.
        # Moved up here so every branch below can use the same value.
        # Test Skin's own hint bar, by contrast, genuinely is a single
        # row (one y=875 line, no separate colour-button row below it
        # at all) -- there is no "upper" row there to hide, so it's
        # correctly left out of this and continues to ignore the
        # setting entirely, per this file's own existing comment in
        # config.py.
        show_hint_text = config_manager.get("ui.show_hint_text_row", True)

        if self._skin_variant in ("test_skin", "jukebox"):

            # 1.5.005: jukebox hint bar -- five cream boxes (see the background picture): hint text on the
            # first row, colour-button icon (drawn into the picture) + its label on the second row; the
            # key icons in the last box are part of the picture too.
            def jh(x, y, w, h, name, align):
                y, h = int(y * 1017 / 1024), int(h * 1017 / 1024)
                return (
                    f'<widget name="{name}" {rect(x, y, w, h)} '
                    f'font="Bold;{max(10, int(20 * sx))}" halign="{align}" valign="center" noWrap="1" '
                    f'foregroundColor="{palette["hint_fg"]}" transparent="1"/>'
                )

            hint_bar_xml = "\n".join((
                *((
                    jh(186, 912, 218, 36, "hint_text_ok", "center"),
                    jh(424, 912, 236, 36, "hint_text_menu", "center"),
                    jh(680, 912, 342, 36, "hint_text_info", "center"),
                    jh(1044, 912, 240, 36, "hint_text_help", "center"),
                    jh(1304, 912, 316, 36, "hint_text_exit", "center"),
                ) if show_hint_text else ()),
                jh(272, 950, 134, 36, "hint_color_red", "left"),
                jh(518, 950, 140, 36, "hint_color_green", "left"),
                jh(788, 950, 232, 36, "hint_color_yellow", "left"),
                jh(1156, 950, 128, 36, "hint_text_blue", "left"),
            ))

        elif self._skin_variant == "vintage_radio":

            # Round 173, per direct request/device photo: the icon's
            # own widget box (34px) was too small for the real icon
            # file's own actual dimensions, clipping it to just its
            # own top-left corner rather than showing the whole
            # image -- Enigma2's Pixmap widgets don't scale their own
            # source image to fit the declared box, they draw it at
            # native size and clip whatever doesn't fit. Raised to a
            # fixed 56px, comfortably larger than any typical Enigma2
            # button icon's own real size, rather than guessing at the
            # exact dimensions of this specific file without direct
            # access to the device to measure it.
            #
            # Also restored real text next to each icon -- an earlier
            # attempt this same round mistakenly hid the colour row's
            # own text widgets entirely (1x1, invisible) instead of
            # only dropping the redundant colour-name PREFIX ("RED:"
            # etc) the icon itself now conveys. The underlying Label
            # objects (__init__, this file's own round 173 comment)
            # now hold the shorter "Remove"/"Add"/"Lyrics"/"Player/
            # Info" text specifically for vintage_radio, so simply
            # giving them a real position here (icon width + 8px to
            # its right, matching system_skin's own icon+text layout)
            # is enough -- no further text-content change needed here.
            icon_size_vr = 56

            def fixedColorIcon(name, x, y):

                path = skin_adapter.fixedButtonbarImage(name, fallback=None)

                if not path:
                    return ""

                return (
                    f'<widget name="hint_icon_{name}" '
                    f'{rect(x, y, icon_size_vr, icon_size_vr)} '
                    f'pixmap="{path}" alphatest="blend" transparent="1"/>'
                )

            # Round 174, per direct request/device photo: icons sat
            # visibly higher than the text's own baseline despite
            # being mathematically centred on the same line as the
            # text box -- text rendering typically reserves extra
            # space below the baseline for descenders, making a
            # geometrically-centred icon look higher by comparison.
            # Nudged down by a fixed 14px to compensate.
            icon_y_vr = 918 + (42 - icon_size_vr) // 2 + 14
            # Round 175, per direct request/device photo: text moved
            # down (918 -> 926, closer to the icon's own vertical
            # centre) and left (gap to the icon reduced from 8px to
            # 2px) for a tighter, better-aligned icon+text pairing.
            text_y_vr = 926

            # Round 209: this text row (y=862) is omitted the same way
            # light/dark's own is (see this file's own round 209
            # comment near show_hint_text's definition) -- the RED/
            # GREEN/YELLOW/BLUE icon+label row below it (y~918-926)
            # already identifies every colour action on its own and is
            # left untouched either way.
            hint_text_row_xml_vr = f"""
            <widget name="hint_text_ok"
                    {rect(210, 862, 170, 40)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(575, 862, 300, 40)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(990, 862, 300, 40)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_help"
                    {rect(1285, 862, 170, 40)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(1490, 862, 195, 40)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>
            """ if show_hint_text else ""

            # 1.5.003: MENU text and the GREEN icon+label moved 65px left and widened, the YELLOW label
            # widened (longer translations such as "Impostazioni" / "Info a schermo intero" wrapped to two rows)
            hint_bar_xml = f"""
            {hint_text_row_xml_vr}

            {fixedColorIcon("red", 210, icon_y_vr)}
            <widget name="hint_color_red"
                    {rect(210 + icon_size_vr + 2, text_y_vr, 220, 42)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="#FF4444"
                    transparent="1"/>

            {fixedColorIcon("green", 575, icon_y_vr)}
            <widget name="hint_color_green"
                    {rect(575 + icon_size_vr + 2, text_y_vr, 240, 42)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="#44DD44"
                    transparent="1"/>

            {fixedColorIcon("yellow", 990, icon_y_vr)}
            <widget name="hint_color_yellow"
                    {rect(990 + icon_size_vr + 2, text_y_vr, 420, 42)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="#DDDD44"
                    transparent="1"/>

            {fixedColorIcon("blue", 1490, icon_y_vr)}
            <widget name="hint_text_blue"
                    {rect(1490 + icon_size_vr + 2, text_y_vr, 260, 42)}
                    font="Bold;{max(10, int(23 * sx))}"
                    valign="center"
                    foregroundColor="#4488FF"
                    transparent="1"/>
            """

        elif self._skin_variant in ("light", "dark"):

            # Round 164, per direct request: replaces rounds 160-163's
            # own OpenViX-only Components.Addons.ButtonSequence/
            # ColorButtonsSequence "addon" widgets entirely, after
            # three full device-test rounds left both genuinely
            # unresolved (ButtonSequence rendered nothing under any
            # tested configuration; ColorButtonsSequence only ever
            # rendered two of its own four connection entries,
            # regardless of their order in that attribute). Uses
            # plain, standard Label widgets instead -- the exact same
            # mechanism Light/Dark's own hint bar below already uses,
            # proven working -- coloured via enigma_skin.py's own
            # skin_adapter, which reads the active Enigma2 skin's own
            # colours using standard, cross-image APIs (Components.
            # Skin.skinVariables, Tools.Directories.resolveFilename)
            # rather than an OpenViX-only mechanism, falling back to
            # this project's own fixed colours cleanly wherever the
            # active skin doesn't provide something in particular.
            #
            # Two rows, per the user's own explicit priority
            # ("väripainikkeet ensin alhaalla, sen jälkeen muut" --
            # colour buttons shown first, at the bottom): RED/GREEN/
            # YELLOW/BLUE (all four confirmed genuinely bound on
            # MainScreen -- redPressed/greenPressed/
            # _showLyricsFullscreen/activePanelPressed) sit in the
            # lowest row, at the exact same y/height Light/Dark's own
            # single row already uses below; OK/MENU/EPG-INFO/HELP/
            # EXIT sit in a second row directly above it. hint_text_
            # blue moves into the colour row here rather than sitting
            # with OK/MENU/INFO/EXIT the way it does for Light/Dark,
            # since it's a colour-button action, not a generic one.
            #
            # No capability gate is needed before this branch runs
            # (unlike round 160's own hasOpenViXButtonAddons() check)
            # -- every enigma_skin.py lookup already degrades to this
            # project's own fallback value on its own, so this works
            # unconditionally on any Enigma2 image.

            # Round 177: the former red_color/green_color/yellow_color/
            # blue_color constants (used to force each colour button's
            # own TEXT to that colour, since the old hand-drawn Label
            # widgets had no icon distinguishing them otherwise) are
            # gone -- __ButtonTextRed__ etc (skin_default.xml) render
            # with the active skin's own standard button-text colour
            # instead, matching every other Enigma2 screen's own
            # colour row (icon carries the colour meaning, not the
            # text), and the original reference screenshot this round
            # started from.
            hint_color = skin_adapter.color("highlight", default=palette["hint_fg"])

            # Round 208, per direct request ("Näytä ylempi ohjerivi
            # (Oletuksena: Kyllä)" -- let the user hide the OK/MENU/
            # EPG-INFO/HELP/EXIT text row above the colour-button row):
            # show_hint_text (read once, now up near test_skin/
            # vintage_radio's own branches above -- see this file's own
            # round 209 comment there) decides below whether the five
            # hint_text_* widgets are included in this branch's own
            # hint_bar_xml at all. The colour-button row itself
            # (buttonTemplatePanel/bundledIcon) is untouched either
            # way -- it already fully identifies every action on its
            # own, which is exactly why hiding only the text row above
            # it is safe.

            # Round 166, per direct request/device photo: real colour-
            # button icons (buttons/red.png etc, confirmed present at
            # /usr/share/enigma2/ViX-Common/buttons/ on the user's own
            # device) placed in front of each colour's own text.
            # skin_adapter.buttonbarImage()'s own existing candidate
            # list already tries exactly "buttons/<colour>.png" via
            # resolveFilename(SCOPE_SKIN_IMAGE, ...) -- no change
            # needed in enigma_skin.py itself, only this new usage of
            # it. Baked directly into a plain (non-addon) pixmap=
            # attribute, resolved to an absolute path before this XML
            # string is built, the same proven mechanism every other
            # image in this project's own generated skins already
            # uses -- not the addon mechanism rounds 160-163 could
            # never get to render anything. fallback=None means the
            # icon widget is simply left out (0x0, invisible) rather
            # than shown broken when the active skin has nothing at
            # this path; the text alone still carries the meaning.
            #
            # Round 177, per direct device confirmation: replaced by
            # Enigma2's own core-shipped __ButtonRed__/__ButtonGreen__/
            # __ButtonYellow__/__ButtonBlue__ skin panels (skin_default.xml,
            # confirmed resolvable and renderable from a MediaPlayer3
            # screen via the round 176 isolated probe screen, now
            # removed). Each is a self-contained icon+text pair driven
            # entirely by a "key_red"/"key_green"/"key_yellow"/
            # "key_blue" StaticText source (see this file's own
            # round 177 self["key_yellow"]/self["key_blue"] additions
            # below) -- Enigma2 resolves the icon itself from whatever
            # skin is active and sizes/positions it using its own
            # standard button-icon convention, the same one every
            # other Enigma2 screen's colour row already uses. This
            # removes the icon-size/position guessing rounds 166-175
            # needed for Vintage Radio's own separate, hand-drawn
            # branch entirely -- there is no icon_size to compute or a
            # buttonbarImage() lookup to fall back on here any more.
            #
            # NOT YET CONFIRMED on a real device: whether the icon's
            # own size, drawn using Enigma2's own global skin scale
            # factor ("*f", resolved against whatever the receiver's
            # actual active skin.xml declares), visually matches this
            # project's own hand-computed sx/sy-scaled text sitting
            # right next to it in the same row. The isolated probe
            # screen confirmed the panel resolves and renders
            # something real, not that its exact size/alignment here
            # is correct -- the next device photo is what actually
            # answers that.
            def buttonTemplatePanel(color_name, x, y, width=280):

                # Round 179, per direct device report ("buttonbar ei ole
                # päivittynyt" -- the whole colour row was completely
                # absent, not merely misaligned): this helper was the one
                # place in this branch NOT going through rect() -- every
                # other widget here scales its position/size by sx/sy
                # (real screen size / DESIGN_WIDTH,DESIGN_HEIGHT -- see
                # this file's own rect() a few lines above). On the
                # user's own device the actual window was 1280x720
                # (sx=~0.71, sy=~0.70) -- unscaled positions like y=959
                # alone already sit below a 720px-tall window, so every
                # panel landed off-screen. Position and size below are
                # scaled by sx/sy the same way rect() does for every
                # sibling widget, which fixed the missing row.
                #
                # Round 180, per direct device report/screenshot ("kaikki
                # alimman rivin tekstit ovat harmaita" -- every colour
                # button's own text rendered in a washed-out grey next to
                # the OK/MENU/EPG-INFO/HELP/EXIT row's own solid
                # foregroundColor="{hint_color}" text): confirmed from
                # skin_default.xml itself (uploaded this round) that
                # __ButtonTextRed__/__ButtonTextGreen__/__ButtonTextYellow__/
                # __ButtonTextBlue__ (the text half of round 177's own
                # __ButtonRed__ etc panels) specify no foregroundColor of
                # their own at all -- they simply inherit whatever muted
                # default the active device skin happens to use for
                # generic button text, which is not this project's own
                # hint_color. __ButtonGraphicRed__ etc (the icon half),
                # by contrast, is a plain Pixmap widget with no colour to
                # override -- still exactly the same confirmed-working,
                # no-size-guessing mechanism round 177 introduced. So
                # this keeps using the core __ButtonGraphic<Color>__
                # panel for the icon (unchanged), but now renders the
                # text itself as this project's own plain Label widget
                # (same "key_<color>" StaticText source, same mechanism
                # every other Label in this file already uses) with an
                # explicit foregroundColor="{hint_color}" -- matching the
                # OK/MENU/EPG-INFO/HELP/EXIT row above it exactly, rather
                # than leaving it to the active skin's own unrelated
                # default.
                # Round 183, per direct request: colour buttons move to
                # sit directly under the OK/MENU/EPG-INFO/HELP columns
                # (see this round's own comment further below) --
                # width defaults to 280 rather than round 177-182's own
                # 300, freeing a little extra breathing room now that
                # neighbouring columns are only ~316-420px apart instead
                # of the old ~470-480px, given the actual rendered
                # content (a 30px icon + a short word) never came close
                # to using the full declared width anyway.
                icon_size = 30
                text_offset = 38
                return (
                    f'<panel position="{int(x * sx)},{int(y * sy)}" '
                    f'size="{int(width * sx)},{int(40 * sy)}">'
                    f'<panel position="0,0" '
                    f'size="{int(icon_size * sx)},{int(icon_size * sy)}">'
                    f'<panel name="__ButtonGraphic{color_name.capitalize()}__"/>'
                    f"</panel>"
                    f'<widget source="key_{color_name}" render="Label" '
                    f'position="{int(text_offset * sx)},0" '
                    f'size="{int((width - text_offset) * sx)},{int(40 * sy)}" '
                    f'font="Bold;{max(10, int(19 * sx))}" '
                    f'valign="center" halign="left" '
                    f'foregroundColor="{hint_color}" transparent="1"/>'
                    f"</panel>"
                )

            # Round 180 introduced a single clumped group of four core
            # icon panels (TEXT/HELP/MENU/INFO) at the row's far right.
            # Rounds 181-182 tried pairing each icon with a colour
            # button, then spreading them one-per-hint_text_* column.
            # Round 183 clarified the actual intent: ALL of OK/MENU/
            # INFO/HELP/EXIT cluster together under "EXIT", while the
            # four colour buttons sit under OK/MENU/EPG-INFO/HELP --
            # confirmed working on device, but round 183's OK/EXIT icons
            # still came from a per-device lookup (skin_adapter.
            # buttonbarImage()), which is exactly why EXIT needed a
            # hyphen-filename fix that round and OK still looked
            # slightly off (a generic system icon, not designed to sit
            # in this row).
            #
            # Round 184, per direct request ("OK ja exit kuvakkeet
            # pitaa vaihtaa ... Laitetaan kaikki kuvakkeet ohjelman
            # mukaan" -- replace OK/EXIT, and ship every icon bundled
            # with the program instead): all five icons -- OK/MENU/
            # INFO/HELP/EXIT -- are now this project's own bundled,
            # pre-made-transparent 35x25 PNGs (resources/buttons/
            # key_<name>.png, BUTTON_ICON_PATH in paths.py), replacing
            # BOTH the per-device buttonbarImage() lookup (OK/EXIT) AND
            # Enigma2's own core __Key*AutoTemplate__ panels (MENU/
            # INFO/HELP) entirely. This removes every remaining size/
            # offset guess this buttonbar needed rounds 177-183 (no
            # more per-panel internal-offset compensation, no more
            # per-device "does this file even exist" uncertainty) --
            # the exact same icon renders identically on every device,
            # matching the user's own explicit reason for this change.
            # The user supplied the OK/EXIT source images directly
            # (backgrounds made transparent here the same way the
            # existing MENU/INFO/HELP crops already were: flood-filled
            # from the image border so only the true background clears,
            # leaving the white "OK"/"EXIT" lettering inside the badge
            # untouched); MENU/INFO/HELP reuse the device's own already-
            # transparent files as-is.
            def bundledIcon(name, x_px, y):

                # Round 185, per direct device report ("Ilmeisesti tila ei
                # riitä 35x25 kokoiselle kuvakkeelle ... kaikista
                # kuvakkeista jää oikea reuna näkymättä" -- apparently
                # there isn't room for a 35x25 icon, EVERY icon is
                # missing its own right edge): this was never a
                # too-close-to-the-screen-edge problem -- it hit every
                # single icon individually, not just the last one. The
                # real cause: this helper used to build its box with
                # rect(x, y, 35, 25), which -- exactly like every other
                # widget in this branch -- scales the box's own WIDTH/
                # HEIGHT by sx/sy too (~0.71x/0.70x on the user's real
                # 1280x720 device), shrinking a nominal 35x25 box down to
                # roughly 25x18 real pixels. But the bundled PNGs
                # themselves (resources/buttons/key_<name>.png) are a
                # fixed, real 35x25 pixels, and per this file's own
                # established round 173 precedent, Enigma2 Pixmap widgets
                # draw their source image at its NATIVE pixel size
                # regardless of the declared box, clipping whatever
                # doesn't fit -- so the box itself, not the image, was
                # cutting off the right/bottom of every icon.
                #
                # Fixed by only scaling the icon's own POSITION (so it
                # still lines up with the rest of the scaled layout,
                # exactly like every other widget here) while keeping the
                # box at the bundled PNG's real, unscaled 35x25 size, so
                # the full image always has room to render. x_px is
                # therefore already a final, real screen-pixel X
                # (computed below in real pixel space, not design
                # space) -- unlike every other helper in this branch, it
                # is NOT multiplied by sx again here.
                path = os.path.join(BUTTON_ICON_PATH, f"key_{name}.png")
                return (
                    f'<widget name="hint_icon_{name}" '
                    f'position="{int(x_px)},{int(y * sy)}" '
                    f'size="35,25" '
                    f'pixmap="{path}" alphatest="blend" transparent="1"/>'
                )

            # Round 184, per direct request ("exit-teksti tarvitsee
            # siirtaa vasemmalle ... tasainen jako kaikille" -- EXIT's
            # own text needs to move left so the whole icon cluster fits
            # under it, and the other hint_text_* columns should move
            # too for an even split): OK/MENU/EPG-INFO/HELP columns are
            # evenly spaced across the row (369px apart in design space).
            column_x = [104, 473, 842, 1211]
            x_ok, x_menu, x_info, x_help = column_x

            # Round 185, per direct device report (see bundledIcon()
            # above): since each icon now keeps its own real, unscaled
            # 35x25 pixel size, the whole 5-icon cluster's total width is
            # also a fixed number of real pixels -- it does NOT shrink or
            # grow with sx the way every other widget in this row does.
            # Working out its position in design-space and then letting
            # rect()-style scaling apply again would silently re-shrink
            # it exactly like the bug just fixed above. So its position
            # is computed directly in real screen pixels here, anchored
            # to the screen's own actual right edge (`width`, the real
            # pixel width this method was called with) minus a fixed
            # margin -- this guarantees the whole cluster fits on-screen
            # regardless of the device's resolution/scale factor, unlike
            # the previous design-space column (x=1580), which only
            # happened to fit inside DESIGN_WIDTH=1808 and clipped for
            # real on this user's actual 1280x720 device.
            #
            # Round 186, per direct device report on 1.1.026 ("Kuvakkeiden
            # välin voisi pienentää takaisin 6px, niin myös exit-kuvake
            # mahtuu kokonaan alueelle. Muuten on hyvän näköinen" -- the
            # gap could go back down to 6px, so EXIT fits completely too;
            # otherwise it looks good): round 185's own 10px gap widened
            # this cluster back out; the cluster's right edge is anchored
            # to (width - right_margin) regardless of gap -- it's the
            # LEFT edge and each icon's own individual position that
            # shift with gap size, so a tighter gap is what actually
            # brings EXIT fully clear per the user's own direct
            # confirmation on the real device. Back to 6px.
            #
            # Round 187, per direct device report on 1.1.027 ("Nyt voisi
            # siirtää koko ryhmää vähän vasemmalle, niin myös exit-kuvake
            # siirtyy vasemmalle ja on sitten kokonaan laatikon sisällä"
            # -- the whole group could move a bit further left, so EXIT
            # moves left too and ends up fully inside the box): the
            # user's own screenshots show EXIT still sitting right at the
            # screen's physical edge even with a 16px real-pixel margin,
            # so right_margin alone was cut too tight on this device --
            # raised to 40px, shifting the whole cluster (and every icon
            # in it) 24 real pixels further left, per the user's own
            # direct request.
            icon_w, icon_h = 35, 25
            icon_gap = 6
            cluster_width = icon_w * 5 + icon_gap * 4
            right_margin = 40
            x_icon_ok = max(0, width - right_margin - cluster_width)
            x_icon_menu = x_icon_ok + icon_w + icon_gap
            x_icon_info = x_icon_menu + icon_w + icon_gap
            x_icon_help = x_icon_info + icon_w + icon_gap
            x_icon_exit = x_icon_help + icon_w + icon_gap

            # hint_text_exit (the label row above the icons) lines up
            # with the icon cluster's own real start position -- divided
            # back through sx so rect()'s own scaling (applied identically
            # to every other widget in this row) reproduces that same
            # real pixel position, moving EXIT's text left along with the
            # icons it now sits above ("siirtää Exit-teksti vielä vähän
            # vasemmalle").
            x_exit = (x_icon_ok / sx) if sx else x_icon_ok

            # Round 208: the five text-row widgets below are omitted
            # from hint_bar_xml entirely when show_hint_text is off --
            # Python still creates self["hint_text_ok"] etc
            # unconditionally further down (this file's own established
            # "a skin may omit a widget Python creates" convention,
            # already relied on just above for hint_text_blue), so
            # simply leaving them out of the XML string here is safe.
            hint_text_row_xml = f"""
            <widget name="hint_text_ok"
                    {rect(x_ok, 921, 230, 38)}
                    font="Bold;{max(10, int(19 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(x_menu, 921, 330, 38)}
                    font="Bold;{max(10, int(19 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(x_info, 921, 330, 38)}
                    font="Bold;{max(10, int(19 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_help"
                    {rect(x_help, 921, 230, 38)}
                    font="Bold;{max(10, int(19 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(x_exit, 921, 210, 38)}
                    font="Bold;{max(10, int(19 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>
            """ if show_hint_text else ""

            hint_bar_xml = f"""
            {hint_text_row_xml}

            {buttonTemplatePanel("red", x_ok, 959)}

            {bundledIcon("ok", x_icon_ok, 959)}
            """

            # Round 177: GREEN/YELLOW/BLUE each replace their own
            # former colorIcon()+Label pair the exact same way RED
            # just did above -- self-contained __ButtonGreen__/
            # __ButtonYellow__/__ButtonBlue__ panels, driven by
            # "key_green"/"key_yellow"/"key_blue" StaticText sources
            # (see this file's own round 177 additions further down).
            # hint_text_blue (the plain Label widget) is no longer
            # referenced by system_skin's own hint_bar_xml at all --
            # still created unconditionally in __init__ for the other
            # variants, simply unused here now, matching this file's
            # own established "a skin may omit a widget Python
            # creates" convention.
            # Round 185: "blue" (the HELP colour button, the column
            # immediately to the left of the icon cluster) gets a
            # slightly narrower box than the other three colour buttons
            # (260 instead of the default 280) -- now that the icon
            # cluster's own position is computed independently in real
            # screen pixels (see bundledIcon()/x_icon_ok above) rather
            # than always starting exactly at the EXIT column, the two
            # could theoretically sit close enough to overlap by a few
            # pixels on some resolutions; this box is just an invisible
            # hit-box (no background), so shrinking it costs nothing
            # visually while guaranteeing clearance.
            hint_bar_xml += f"""
            {buttonTemplatePanel("green", x_menu, 959)}

            {buttonTemplatePanel("yellow", x_info, 959)}

            {buttonTemplatePanel("blue", x_help, 959, width=260)}

            {bundledIcon("menu", x_icon_menu, 959)}

            {bundledIcon("info", x_icon_info, 959)}

            {bundledIcon("help", x_icon_help, 959)}

            {bundledIcon("exit", x_icon_exit, 959)}
            """

        else:

            hint_bar_xml = f"""
            <widget name="hint_text_ok"
                    {rect(104, 950, 230, 50)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_blue"
                    {rect(420, 950, 330, 50)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(840, 950, 230, 50)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(1160, 950, 290, 50)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(1540, 950, 230, 50)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>
            """

        # Round 93, per direct request -- one Label widget per row of
        # MainScreen.LYRICS_WINDOW_ROWS, stacked top-to-bottom over
        # the exact same box info_content occupies below. Font family
        # for the bold row matches info_title's own existing "Bold;"
        # literal (not the theme's regular font_family) -- same
        # convention already used elsewhere in this skin.
        lyrics_window_widgets = []

        # Round 119, per direct request (a real, structural bug found
        # via "kun testin vieritys alkaa, niin tekstit hyppää liian
        # alas" -- once actual scrolling starts, the text jumps too
        # far down): these 13 rows were ALWAYS positioned with
        # hardcoded x=931/width=841/y-start=560, completely ignoring
        # in_content_rect -- so every earlier round's own adjustment
        # to that box (113 through 118) only ever affected the STATIC
        # info_content placeholder, never the actual scrolling lyrics
        # rows that replace it the moment real synced lyrics start
        # (round 93's own mechanism). Now built from in_content_rect
        # directly, so both are always in agreement, for every variant.
        lyrics_row_y = in_content_rect[1]

        # Round 195: system_skin_lyrics_rows takes the same precedence
        # test_skin_lyrics_rows already had -- both are None for every
        # variant that doesn't set them (Light/Dark), so only one of
        # the three can ever be non-None for a given build.
        if test_skin_lyrics_rows is not None:

            active_lyrics_rows = test_skin_lyrics_rows

        elif system_skin_lyrics_rows is not None:

            active_lyrics_rows = system_skin_lyrics_rows

        else:

            active_lyrics_rows = MainScreen.LYRICS_WINDOW_ROWS

        # Round 120: stashed the same way self._lyrics_font_family/
        # self._lyrics_font_scale already are above -- _showLyricsWindow()'s
        # own runtime font-sizing (round 93) referenced the shared
        # MainScreen.LYRICS_WINDOW_ROWS class constant directly, which
        # would have kept using Light/Dark's own bigger font sizes for
        # test_skin even after this round's own smaller row heights
        # went in above, overflowing each row's own now-smaller box.
        self._lyrics_window_rows = active_lyrics_rows

        for row_index, (row_height, row_font_size, row_bold) in enumerate(active_lyrics_rows):

            row_font_family = "Bold" if row_bold else font_family

            lyrics_window_widgets.append(
                f'<widget name="lyrics_line_{row_index}"\n'
                f'        {rect(in_content_rect[0], lyrics_row_y, in_content_rect[2], row_height)}\n'
                f'        font="{row_font_family};{max(10, int(row_font_size * sx))}"\n'
                f'        halign="left"\n'
                f'        valign="center"\n'
                f'        foregroundColor="{panel_text_color}"\n'
                f'        {panel_background_attr}/>'
            )

            lyrics_row_y += row_height

        lyrics_window_xml = "\n\n            ".join(lyrics_window_widgets)

        return f"""
        <screen name="MediaPlayer3MainScreen"
                position="0,0"
                size="{width},{height}"
                backgroundColor="{background_color}"
                title="{get_version_string()}">

            <!-- Device test round 50: rewritten to match the new
                 background images (mainscreen_player_active.png /
                 mainscreen_info_active.png, resources/skins/light/hd/).
                 Header colouring for Player/Playlist/Information now
                 lives entirely in whichever background image is
                 currently decoded (see _decodeBackgroundImage()'s own
                 docstring for the swap logic), replacing the old
                 <panel>_title_bg_normal/active widget pairs entirely.
                 Text stays real, translatable widgets throughout
                 (round 45's own lesson from MusicLibraryScreen,
                 applied here from the start rather than needing its
                 own follow-up round to fix). The background widget
                 itself still uses the RAW width/height (not rect()),
                 for the same reason round 49 established: aspect-
                 ratio-safe scaling independent of this design space,
                 which still matters even though DESIGN_WIDTH/HEIGHT
                 now matches the background image's own native size:
                 the background's OWN scaling is handled entirely by
                 ePicLoad, this design space is only for the OTHER
                 widgets below. -->

            <!-- Round 96: same zPosition fix as MainMenu's own round
                 95 fix for a title flashing then hiding behind this
                 background once its own async decode completes;
                 explicit, permanent z-order pin, immune to decode
                 timing. -->
            <widget name="background"
                    position="0,0"
                    size="{width},{height}"
                    zPosition="-1"
                    alphatest="blend"/>

            <!-- Top card: Player header + cover art + Artist/Album/
                 Track/status. Card itself lives in the background
                 image; only its dynamic content is real widgets. -->

            <!-- Device test round 52: header text styling matched
                 to MusicLibraryScreen's own exactly, per direct
                 request: "Bold" font family used directly (not this
                 file's own theme-based font_family variable, the same
                 choice MusicLibraryScreen already made), size 34, and
                 a genuine normal/active colour-switching pair (the
                 single-widget version before this round had one fixed
                 colour regardless of which panel was active: the
                 background bar changed colour on switch, the text
                 never did). Colours are the exact same hex values as
                 MusicLibraryScreen's own light-theme palette
                 (header_inactive_fg/header_active_fg), hardcoded here
                 rather than importing that dict, since MainScreen
                 doesn't otherwise depend on MusicLibraryScreen's own
                 module. -->

            <widget name="player_title_normal"
                    {rect(*player_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="player_title_active"
                    {rect(*player_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <!-- Round 95, per direct request ("Ylimpänä voisi lukea
                 MediaPlayer3 sekä mainscreenissä ja mainmenussa"):
                 app branding + a clock, sharing the Player panel's
                 own top row (the header bar already spans the full
                 screen width in the background image with nothing to
                 its right; see mainscreen_player_active.png). -->

            <!-- Round 96, per direct request: centered, bigger, with
                 the version number appended ("Mainscreen-ikkunassa
                 MediaPlayer3 voisi lukea keskellä vähän isommalla
                 fontilla ja versionumero perässä"); clock right-
                 aligned to match "remaining"'s own right edge (1772)
                 and font size (32) so the two line up ("Kelloa voisi
                 siirtää vähän vasemmalle, että on samassa linjassa ja
                 saman kokoisella fontilla kuin jäljellä oleva aika");
                 both now have normal/active pairs, coloured the same
                 way player_title's own pair already is (header_active_
                 fg while the Player panel is active, header_inactive_
                 fg otherwise); "Tekstien väri voisi seurata otsikon
                 aktiivisuutta, kuten nyt Soitin-teksti". -->

            <widget name="app_branding_normal"
                    {rect(*app_branding_rect)}
                    font="Bold;{max(10, int(36 * sx))}"
                    halign="center"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="app_branding_active"
                    {rect(*app_branding_rect)}
                    font="Bold;{max(10, int(36 * sx))}"
                    halign="center"
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="task_banner"
                    {rect(*banner_rect)}
                    font="Bold;{max(10, int(24 * sx))}"
                    halign="right"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="clock_normal"
                    {rect(*clock_rect)}
                    font="Bold;{max(10, int(32 * sx))}"
                    halign="{clock_halign}"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="clock_active"
                    {rect(*clock_rect)}
                    font="Bold;{max(10, int(32 * sx))}"
                    halign="{clock_halign}"
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="cover"
                    {rect(*cover_rect)}
                    alphatest="blend"/>

            <widget name="meta"
                    {rect(*meta_rect)}
                    {font(36)}
                    halign="left"
                    foregroundColor="{panel_text_color}"
                    {panel_background_attr}/>

            <widget name="media"
                    {rect(*media_rect)}
                    {font(38)}
                    halign="left"
                    foregroundColor="{panel_text_color}"
                    {panel_background_attr}/>

            <widget name="status"
                    {rect(*status_rect)}
                    {font(22)}
                    halign="left"
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    {panel_background_attr}/>

            <!-- Progress bar card: grown taller (round 50) so the
                 bar row AND the track-position row underneath both
                 fit inside the card's own bottom edge; previously
                 the track-position text spilled out below the card
                 entirely. -->

            <widget name="elapsed"
                    {rect(*elapsed_rect)}
                    {font(32)}
                    halign="left"
                    valign="center"
                    {panel_background_attr}
                    foregroundColor="{panel_text_color}"/>

            <widget name="progressbar"
                    {rect(*progress_rect)}
                    borderWidth="1"
                    backgroundColor="{progress_track_color}"
                    foregroundColor="{progress_color}"/>

            <widget name="remaining"
                    {rect(*remaining_rect)}
                    {font(32)}
                    halign="right"
                    valign="center"
                    {panel_background_attr}
                    foregroundColor="{panel_text_color}"/>

            <widget name="queueposition"
                    {rect(*queue_rect)}
                    {font(24)}
                    halign="center"
                    valign="center"
                    {panel_background_attr}
                    foregroundColor="{panel_text_color}"/>

            <!-- Playlist card (left) and Information card (right):
                 headers now match Player's own treatment above.
                 Coloured bar lives in the background image, text is
                 a real widget positioned to sit next to that bar's
                 own icon. -->

            <widget name="playlist_title_normal"
                    {rect(*pl_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="playlist_title_active"
                    {rect(*pl_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="playlist_list"
                    {rect(*pl_list_rect)}
                    {panel_background_attr}
                    foregroundColor="{panel_text_color}"
                    {selection_attr}
                    scrollbarMode="showOnDemand"/>

            <widget name="info_title_normal"
                    {rect(*in_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="info_title_active"
                    {rect(*in_title_rect)}
                    font="Bold;{max(10, int(34 * sx))}"
                    halign="left"
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="info_content"
                    {rect(*in_content_rect)}
                    {font(info_content_font_size)}
                    halign="left"
                    foregroundColor="{panel_text_color}"
                    {panel_background_attr}/>

            {lyrics_window_xml}

            {hint_bar_xml}

        </screen>
    """

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def __init__(self, session):

        # self.skin must be set *before* Screen.__init__() runs, since
        # that is what actually applies the skin -- an instance
        # attribute here overrides the (unused, but still present as a
        # documented fallback) class-level default.
        try:
            desktop_size = getDesktop(0).size()

            self.skin = self._buildSkin(desktop_size.width(), desktop_size.height())

            # Device test round 49 -- stored for _decodeBackgroundImage()
            # to use directly, the same fix MusicLibraryScreen's own
            # background image needed in round 40 (querying
            # self["background"].instance.size() at decode time
            # produced a wrong, oversized result on a real device;
            # using the confirmed real values from here instead
            # sidesteps that regardless of the exact mechanism).
            self._screen_width = desktop_size.width()

            self._screen_height = desktop_size.height()

        except Exception as error:

            logger.warning("[MainScreen] Unable to determine desktop size, using design resolution: %s", error)

            self.skin = self._buildSkin(self.DESIGN_WIDTH, self.DESIGN_HEIGHT)

            self._screen_width = self.DESIGN_WIDTH

            self._screen_height = self.DESIGN_HEIGHT

        Screen.__init__(self, session)

        # Round 130: registers this screen with Enigma2's own native
        # help mechanism -- required alongside the HelpableActionMap
        # itself (see the ActionMap construction further down); a
        # real bug report found during this project's own earlier
        # research showed a screen with HelpableActionMaps but a
        # missing call to this exact method left its own HELP button
        # completely inactive, so this is deliberately not skipped.
        HelpableScreen.__init__(self)

        self.session = session

        self._initialized = False

        self._log("Created")

        #
        # MainScreen owns the single PlaybackController instance for the
        # whole application lifetime (ARCHITECTURE.md section 4).
        #
        self._playback = PlaybackController()

        # Round 133, per direct request (GREEN adds the currently
        # playing track to a playlist, RED removes it): MainScreen's
        # own equivalent of BrowserScreen's own self._current_playlist_
        # name -- which playlist GREEN/RED target, remembered across
        # presses so the user isn't asked every single time. See
        # _requireCurrentPlaylist()'s own docstring for the full
        # picker flow.
        self._current_playlist_name = None

        # Round 136, per direct request ("Kehittajatyokalut -sivu
        # voidaan myos poistaa. Siella nakyvat tiedot saisi kaikki
        # tulla lokiin verbose-asetuksella" -- the Developer Tools
        # screen can be removed too; the information it showed should
        # all come to the log at the verbose setting instead): replaces
        # the old interactive DeveloperScreen menu entry with a single
        # startup log dump, a no-op unless Logging Level is Verbose.
        # Called here (self._playback already exists, nothing has
        # played yet) rather than later, so a support request's own
        # log capture always has this near the very top regardless of
        # what the user did afterward.
        logStartupDiagnostics(self._playback)

        # Build 0006 (device test round 3) -- stop whatever's playing
        # (typically live TV) immediately, rather than waiting until
        # the user actually picks a track. A real device test showed
        # TV audio continuing in the background until playback of the
        # first file actually started.
        try:
            self._playback.stopPreviousServiceNow()

        except Exception as error:

            logger.warning("[MainScreen] Unable to stop previous service at startup: %s", error)

        # Avoids re-resolving artwork on every 1-second refresh tick --
        # only re-resolved when the current file changes. Keyed by
        # file (not directory) since Build 0006 embedded artwork can
        # differ track to track within the same directory.
        self._cover_file = _COVER_ART_NOT_YET_CHECKED

        # Round 87 -- the last artwork path _updateCoverArt() actually
        # resolved (embedded/folder/default), cached here so
        # _showCoverArtFullscreen() doesn't need to re-resolve it.
        self._cover_art_path = None

        # Internet Radio station navigation state (Build 0007 --
        # BUILD_0007_PLAN.md "MainScreen Navigation"). Populated by
        # playRadioStation(); LEFT/RIGHT switch _radio_list_name
        # between "favorites"/"history", UP/DOWN step _radio_index
        # within whichever list is currently active.
        self._radio_list_name = self._resolveInitialRadioListName()
        self._radio_list = []
        self._radio_index = -1

        # Build 0009, MAINSCREEN_SPEC.md "Active Panels" -- replaces
        # Build 0008's TEXT-driven _info_view cycle entirely ("The
        # TEXT button is no longer used"). One of "player"/"playlist"/
        # "information"; EPG/INFO cycles through them
        # (activePanelPressed()). Directional-key behaviour actually
        # changing per active panel (MAINSCREEN_SPEC.md's Player/
        # Playlist/Information Panel key tables) is a separate,
        # follow-up piece of work -- this build establishes the panel
        # state and its visual highlighting (skin's
        # player_title/playlist_title/info_title) first.
        self._active_panel = "player"

        # Build 0009, MAINSCREEN_SPEC.md "Playlist Panel" -- which
        # absolute PlaybackQueue/radio-list index each entry currently
        # shown in playlist_list corresponds to, and whether those
        # indices are radio-list or PlaybackQueue indices. Populated
        # by _updatePlaylistPanel(); read by okPressed() to jump to
        # the selected entry.
        self._playlist_panel_indices: list = []
        self._playlist_panel_is_radio = False

        # Build 0009 -- owns the Information Panel's page list,
        # selection and scroll position (INFORMATION_PANEL_SPEC.md).
        # Replaces Build 0008's fixed lyrics/metadata/codec cycle
        # (_info_view, _formatLyricsPanel/_formatMetadataPanel/
        # _formatCodecPanel, all removed) with a dynamically-built
        # page list that also covers Internet Radio (Radio EPG/Now
        # Playing/Station), which the old fixed cycle never did.
        # Round 143, per direct request/device confirmation: plain
        # TXT-format lyrics (InformationPanel's own single-Label
        # getCurrentContent() path, distinct from LRC's own live-
        # windowed getCurrentLyricsWindowData() -- see that method's
        # own docstring) always requested DEFAULT_VISIBLE_LINES (14)
        # regardless of skin variant, even though test_skin's own
        # info_content box (293px, round 142) is far smaller than
        # Light/Dark's own (400px) -- 14 lines' worth of text simply
        # doesn't fit in 293px at any legible size, and the user
        # confirmed this made TXT format specifically hard to read
        # (LRC format was fine, since its own tiered row system was
        # already scaled down correctly for test_skin back in round
        # 142). Fewer lines for test_skin, matching _buildSkin()'s own
        # matching info_content font-size increase below -- both
        # numbers computed together (6 lines * ~44px each ≈ 266px,
        # comfortably inside 293px) rather than picked independently.
        visible_lines = 6 if self._skin_variant in ("test_skin", "vintage_radio", "jukebox") else DEFAULT_VISIBLE_LINES

        self._information_panel = InformationPanel(visible_lines=visible_lines)

        # Build 0008, device test round 8 -- last-fired time per action
        # name, used by _isDebounced() to guard toggle-style handlers
        # against remotes/keymaps that bind an action to both the
        # press AND release hardware events for the same key (confirmed
        # by a device log: KEY_INFO's "Break" event fired
        # infoPressed() a second time, ~230ms after "Make" already had,
        # flipping _view_mode right back before the user could see it
        # settle). A general, remote-agnostic fix rather than trying to
        # detect and special-case specific remote control models --
        # the same technique applies to any other toggle-style handler
        # that turns out to need it later, on this or any other remote.
        self._last_action_time = {}

        # RADIO switches to Internet Radio -- resumes the last-played
        # station if there is one (Build 0007, device test round 3;
        # refined from round 2, which also tracked a "last local file"
        # to resume -- since round 3 changed radio-mode RADIO to open
        # BrowserScreen instead, that tracking is no longer read
        # anywhere and was removed). _last_radio_station is set
        # explicitly wherever a station is actually played
        # (playRadioStation()/_playRadioListEntry()), since MainScreen
        # needs the real station dict, not just a URL, to resume it.
        self._last_radio_station = None

        # Currently selected local playlist for LEFT/RIGHT cycling in
        # favorites view (Build 0007, device test round 3) --
        # mirrors _radio_list_name's role for radio, but for
        # PlaylistManager's stored playlists. None means "not
        # currently playing from a stored playlist" (e.g. a
        # BrowserScreen folder queue) -- the top label falls back to
        # the folder name in that case (_updateTopLabel()).
        self._current_local_playlist_name = None

        # Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu" -- which
        # browser screen ("radio"/"browser"/"playlist"/"podcast"/
        # "music_library") playback most recently started from, so
        # the OK-menu's "Back" item can return there. Set on a
        # successful ("played") close of the relevant screen
        # (_mediaScreenClosed()/_browserClosed()), or directly by
        # playRadioStation() for radio playback that started without
        # opening a screen at all (RADIO key resuming the last
        # station, or the OK startup chooser's "Internet Radio"
        # choice via _startRadioMode()). None means no known origin
        # (e.g. nothing has played yet this session) -- _reopenSourceScreen()
        # falls back to the Main Menu in that case.
        self._last_source_screen = None

        # ePicLoad decodes and scales cover art asynchronously to fit
        # the "cover" widget exactly (fixes a real device bug where an
        # unscaled cover.jpg only showed its top-left corner, zoomed
        # in -- see docs/Claude_notes_build0005.txt). ePicLoad itself
        # is a base Enigma2 binding, identical across images, like
        # eTimer -- used directly, not through compatibility.py.
        # Connecting its PictureData signal IS version-dependent
        # (differs across bindings -- see
        # compatibility.connectPictureDataSignal()), so that one step
        # goes through compatibility.py.
        self._picload = ePicLoad()
        compatibility.connectPictureDataSignal(self._picload, self._onCoverArtDecoded)

        # Device test round 49 -- separate ePicLoad instance for the
        # new background image (resources/skins/light/hd/
        # mainscreen_background.png for now; dark/SD variants and the
        # rest of MusicLibraryScreen's own variant/tier selection
        # machinery are deferred until this validates on a real
        # device -- see _decodeBackgroundImage()'s own docstring).
        # Can't reuse self._picload above for this: that instance is
        # already dedicated to cover art, which decodes independently
        # and would race with a background decode on the same
        # instance's own single PictureData callback.
        self._background_picload = ePicLoad()
        compatibility.connectPictureDataSignal(self._background_picload, self._onBackgroundImageDecoded)

        # Periodic refresh timer (MAINSCREEN_SPEC.md "Screen Refresh",
        # typical interval 1 second). eTimer is a base Enigma2 binding,
        # identical across images -- used directly, not through
        # compatibility.py.
        self._refresh_timer = eTimer()
        self._refresh_timer.callback.append(self._onRefreshTimer)

        # Build 0009, device test round 6 -- holds the one-shot retry
        # timer _decodeCoverArt() creates when self["cover"].instance
        # isn't ready yet (see that method's own docstring). Stored on
        # self so the timer object itself isn't garbage-collected
        # before it fires, same reason _refresh_timer is kept here
        # too rather than as a local variable.
        self._pending_cover_retry_timer = None

        self._initialize()

    # ------------------------------------------------------------------

    def _log(self, message: str) -> None:

        logger.info("[MainScreen] %s", message)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _initialize(self) -> None:
        """
        Initialize MainScreen (MAINSCREEN_SPEC.md section 3, Lifecycle).
        """

        self._log("Initializing")

        systeminfo.logSystemInformation()

        # Device test round 49 -- must be created before "cover" (and
        # everything else), matching the skin's own widget order --
        # Round 7's paint-order rule again: Python self[name]=...
        # insertion order is what actually determines paint order, not
        # the skin XML's own declaration order.
        self["background"] = Pixmap()

        # Device test round 50 -- cache of already-decoded background
        # pixmaps, keyed by state ("player"/"info") -- see
        # _decodeBackgroundImage()'s own docstring for why this is
        # needed (called every second from the refresh timer).
        self._background_pixmap_cache = {}

        # Device test round 62 -- guards against starting a second
        # concurrent decode while one is already running; see
        # _decodeBackgroundImage()'s own comment for the real device
        # log that confirmed this was needed.
        self._background_decode_in_progress = False

        self["cover"] = Pixmap()

        # Device test round 52 -- normal/active pairs; text itself is
        # set on both by _updatePanelHighlighting() (only one is ever
        # visible, but both need to be ready with the right text).
        self["player_title_normal"] = Label(_("Player"))
        self["player_title_active"] = Label(_("Player"))
        self["player_title_active"].hide()

        # Round 95/96, per direct request -- app branding (static
        # text + version, set once) and a clock (updated every tick
        # in _onRefreshTimer() like everything else on this screen);
        # normal/active pairs toggled by _updatePanelHighlighting()
        # alongside player_title's own pair, since both sit in the
        # Player panel's own header row.
        app_branding_text = f"MediaPlayer3 {get_short_version()}"

        self["app_branding_normal"] = Label(app_branding_text)

        self["app_branding_active"] = Label(app_branding_text)

        self["app_branding_active"].hide()

        clock_text = time.strftime("%H:%M")

        self["clock_normal"] = Label(clock_text)

        background_tasks.attachBanner(self)

        self["clock_active"] = Label(clock_text)

        self["clock_active"].hide()

        self["meta"] = Label("")
        self["media"] = Label(_("No media selected"))
        self["status"] = Label(_("Ready"))

        self["playlist_title_normal"] = Label(_("Playlist"))
        self["playlist_title_active"] = Label(_("Playlist"))
        self["playlist_title_active"].hide()

        self["playlist_list"] = MenuList([])

        self["info_title_normal"] = Label(_("Information"))
        self["info_title_active"] = Label(_("Information"))
        self["info_title_active"].hide()

        self["info_content"] = Label("")

        # Round 93, per direct request -- one Label per
        # MainScreen.LYRICS_WINDOW_ROWS row, hidden until
        # _updateInformationPanel() decides the current page is
        # Lyrics and shows them instead of info_content.
        for row_index in range(len(MainScreen.LYRICS_WINDOW_ROWS)):

            self[f"lyrics_line_{row_index}"] = Label("")

            self[f"lyrics_line_{row_index}"].hide()
        self["elapsed"] = Label("--:--")
        self["progressbar"] = ProgressBar()
        self["remaining"] = Label("--:--")
        self["queueposition"] = Label("")

        # Round 126: MainScreen's own hint bar -- created unconditionally
        # like every other widget here, but only actually visible when
        # the skin variant's own hint_bar_xml defines them (Light/Dark
        # for now, test_skin from round 141); Enigma2 skins are free to
        # omit a defined widget from their own XML, so this is safe
        # regardless of which variants actually use it.
        self["hint_text_ok"] = Label(_("OK: Menu"))

        # Round 173, per direct request/device photo: vintage_radio's
        # own colour row now shows a real icon next to each label
        # (round 172), so the colour NAME itself ("RED:"/"GREEN:"/
        # etc) would be redundant there -- but the actual description
        # ("Remove"/"Add"/etc) still needs to stay, which an earlier
        # attempt this same round mistakenly dropped entirely along
        # with the colour name. Since these are the same Python-side
        # Label objects system_skin's own colour row also uses (with
        # its own icon+full-"RED: Remove"-text layout, where the
        # colour name is NOT redundant, since system_skin's own icon
        # comes from whatever skin happens to be active rather than
        # always being a red/green/yellow shape), the text itself has
        # to be conditional on which variant is actually asking for
        # it, not a single fixed string shared by both.
        blue_hint_text = (
            _("Info") if self._skin_variant in ("vintage_radio", "test_skin", "jukebox") else _("BLUE: Info")
        )

        # Round 126: MainScreen's own hint bar -- created unconditionally
        # like every other widget here, but only actually visible when
        # the skin variant's own hint_bar_xml defines them (Light/Dark
        # for now, test_skin from round 141); Enigma2 skins are free to
        # omit a defined widget from their own XML, so this is safe
        # regardless of which variants actually use it.
        self["hint_text_blue"] = Label(blue_hint_text)
        # Round 190: "MENU: Settings" -- menuPressed() now opens
        # SettingsScreen directly, Main Menu is gone (see its own
        # round 190 comment).
        self["hint_text_menu"] = Label(_("MENU: Settings"))
        self["hint_text_info"] = Label(_("EPG/INFO: Information"))
        self["hint_text_exit"] = Label(_("EXIT: Back"))

        # Round 164, per direct request: system_skin's own colour-
        # button row (RED/GREEN/YELLOW -- BLUE reuses hint_text_blue
        # above, repositioned into this same row for system_skin
        # specifically) needs three genuinely new widget names none
        # of the other variants define in their own hint_bar_xml.
        # Created unconditionally here, matching this file's own
        # established convention above (a skin is free to omit a
        # widget Python creates; only the reverse -- a skin defining
        # one Python never created -- would fail) -- Light/Dark/Test
        # Skin's own skin XML simply never references these three, so
        # they stay harmlessly unused there.
        # Round 189, per direct request ("vihreälle toiminnoksi
        # avaa/lisää" -- GREEN's own hint text now reads "Open/Add"
        # rather than plain "Add", across every skin variant that
        # shows a colour-specific hint at all): greenPressed() itself
        # (see this file's own round 189 comment there) now opens the
        # same menu as OK when there's nothing loaded to add, so the
        # old "Add"-only label no longer described what the button
        # actually does in that state.
        #
        # Round 201, per direct request: GREEN is now a single-purpose
        # "Source" button (always opens the same source-selection query
        # as PVR -- see greenPressed()'s own round 201 comment), and
        # RED now handles both playlist directions via a first Add/
        # Remove choice (see redPressed()'s own round 201 comment), so
        # neither label above still described what its button actually
        # does.
        if self._skin_variant in ("vintage_radio", "test_skin", "jukebox"):

            self["hint_color_red"] = Label(_("Playlist"))
            self["hint_color_green"] = Label(_("Source"))
            self["hint_color_yellow"] = Label(_("Info fullscreen"))

        else:

            self["hint_color_red"] = Label(_("RED: Playlist"))
            self["hint_color_green"] = Label(_("GREEN: Source"))
            self["hint_color_yellow"] = Label(_("YELLOW: Info fullscreen"))

        # Round 167, per direct request/device log: a real crash
        # (skin.SkinError: "Component with name 'hint_icon_red' was
        # not found in skin of screen") -- round 166's own colorIcon()
        # helper generates <widget name="hint_icon_red"> etc in the
        # skin XML whenever skin_adapter.buttonbarImage() finds an
        # icon, but nothing ever created a matching self["hint_icon_
        # red"] Python-side component for Enigma2 to associate it
        # with -- the exact reverse of the "a skin may omit a widget
        # Python creates" safety this file's own round 126 comment
        # documents; the other direction (a skin defining a widget
        # Python never created) fails outright. Created unconditionally
        # here, matching hint_color_red/green/yellow's own convention
        # immediately above -- harmless on every other variant, whose
        # own skin XML never references these four names at all.
        self["hint_icon_red"] = Pixmap()
        self["hint_icon_green"] = Pixmap()
        self["hint_icon_yellow"] = Pixmap()
        self["hint_icon_blue"] = Pixmap()

        # Round 142, per direct request (a real device photo: test_skin's
        # own hint bar text sat directly on top of the reference image's
        # own decorative centre badge): HELP added as a genuinely new
        # sixth hint bar entry -- Enigma2's own native per-screen guide
        # (rounds 130-132) never had one of its own on this bar at all,
        # on any variant, so this also fills a real, pre-existing gap
        # rather than just working around the overlap. Created
        # unconditionally like the other five; only test_skin's own
        # hint_bar_xml defines a matching widget so far (see
        # _buildSkin()'s own round 142 comment) -- Light/Dark keep
        # their existing five-slot layout untouched for now, a
        # reasonable separate follow-up if wanted later.
        self["hint_text_help"] = Label(_("HELP: Help"))

        # Round 134, per direct programmer feedback (see
        # playlistscreen.py's own round 134 comment for the full
        # reasoning): the correct StaticText()/key_red component and
        # naming for round 133's own GREEN/RED playlist add/remove
        # additions. Left unreferenced by any skin XML until round
        # 177, which wires all four ("key_yellow"/"key_blue" newly
        # added alongside) into system_skin's own real colour row
        # (see _buildSkin()'s own round 177 comment) via Enigma2's
        # core __ButtonRed__/__ButtonGreen__/__ButtonYellow__/
        # __ButtonBlue__ skin panels. Text shortened from "Add to
        # Playlist"/"Remove from Playlist" to plain "Add"/"Remove",
        # matching Vintage Radio's own round 173 precedent (redundant
        # once a real colour icon sits next to the text) -- these four
        # component names are still created unconditionally for every
        # skin variant, same as every other hint_* widget in this
        # file; only system_skin's own generated skin XML actually
        # references them.
        # Round 189: "Open/Add" -- matches hint_color_green's own
        # updated text above, for the same reason (greenPressed() now
        # opens the menu when nothing is loaded, not just "Add").
        # Round 201: "Source"/"Playlist" -- matches hint_color_green/
        # hint_color_red's own updated text above (see this file's own
        # round 201 comment there).
        self["key_green"] = StaticText(_("Source"))
        self["key_red"] = StaticText(_("Playlist"))
        self["key_yellow"] = StaticText(_("Info fullscreen"))
        self["key_blue"] = StaticText(_("Info"))

        # Rounds 180-183 used Components.Sources.Boolean ("key_help"/
        # "key_menu"/"key_info") to gate Enigma2's own core
        # __KeyHelpAutoTemplate__ etc panels via ConditionalShowHide.
        # Round 184 replaced those core panels with this project's own
        # bundled icon files (_buildSkin()'s own bundledIcon(), paths.py
        # BUTTON_ICON_PATH) for every one of OK/MENU/INFO/HELP/EXIT, so
        # these three Boolean sources have no skin XML left to gate --
        # removed rather than left dangling and unreferenced.
        #
        # Round 167's own "a skin defining a widget Python never
        # created fails outright" precedent (see hint_icon_red etc, a
        # few lines below) still applies to bundledIcon()'s own plain
        # <widget name="hint_icon_<name>"> elements, so every one of the
        # five needs a matching self["hint_icon_<name>"] = Pixmap()
        # component -- red/green/yellow/blue already exist (below);
        # ok/menu/info/help/exit created here.
        self["hint_icon_ok"] = Pixmap()
        self["hint_icon_menu"] = Pixmap()
        self["hint_icon_info"] = Pixmap()
        self["hint_icon_help"] = Pixmap()
        self["hint_icon_exit"] = Pixmap()

        self._statusbar = StatusBar(self["status"])

        actions = {
            "ok": self.okPressed,
            "cancel": self.exitPressed,
            "play": self.playPressed,
            "pause": self.pausePressed,
            "stop": self.stopPressed,
            "menu": self.menuPressed,
        }

        for action_name in compatibility.getPvrKeyActionNames():
            actions[action_name] = self.pvrPressed

        for action_name in compatibility.getNextTrackKeyActionNames():
            actions[action_name] = self.nextTrackPressed

        for action_name in compatibility.getPreviousTrackKeyActionNames():
            actions[action_name] = self.previousTrackPressed

        # Build 0009, MAINSCREEN_SPEC.md "Player Panel": "CH+ / CH- ->
        # Previous / Next track". Best-effort, same as everywhere else
        # this project has tried CH+/CH- (RadioBrowserScreen/
        # MusicLibraryScreen, Build 0007) -- Build 0007's own device
        # testing left it an open question whether CH+/CH- reaches a
        # custom Screen's ActionMap at all on real hardware (it may be
        # intercepted at the InfoBarGenerics level before ever getting
        # here), so this may turn out to be a no-op in practice. Not
        # confirmed either way for MainScreen specifically yet.
        for action_name in compatibility.getChannelUpKeyActionNames():
            actions[action_name] = self.nextTrackPressed

        for action_name in compatibility.getChannelDownKeyActionNames():
            actions[action_name] = self.previousTrackPressed

        for action_name in compatibility.getSeekForwardKeyActionNames():
            actions[action_name] = self.seekForwardPressed

        for action_name in compatibility.getSeekBackwardKeyActionNames():
            actions[action_name] = self.seekBackwardPressed

        for action_name in compatibility.getRadioKeyActionNames():
            actions[action_name] = self.radioPressed

        # Round 125, per direct request from the programmer's own
        # feedback (feedback.txt: colour buttons currently do nothing
        # at all in this app, and the custom Help screen's rambling
        # text should be a separate "info" screen once HELP itself
        # becomes Enigma2's own native per-screen button guide): the
        # panel cycle (Player <-> Information) that EPG/INFO has done
        # since Build 0009 moves to BLUE, freeing EPG/INFO to open
        # this project's own existing custom help content instead --
        # which is exactly what it already is content-wise (detailed,
        # free-form explanation), just relocated to the button that
        # conventionally carries it. HELP itself is intentionally left
        # bound to the same infoPressed() for now (renamed from
        # helpPressed() in round 139), until a later round
        # replaces it with Enigma2's own HelpableActionMap/HelpMenu
        # mechanism -- a much larger, separate project spanning every
        # screen, not attempted here.
        actions["blue"] = self.activePanelPressed

        # Round 133, per direct request: GREEN adds the currently
        # loaded track to a playlist, RED removes it.
        actions["green"] = self.greenPressed
        actions["red"] = self.redPressed

        # Round 146, per direct request (colour-button audit): YELLOW
        # opens the same fullscreen lyrics view the OK menu's own
        # "Show lyrics fullscreen" choice already leads to --
        # _showLyricsFullscreen() already handles the "no lyrics yet"
        # case gracefully on its own, so no extra guard is needed here.
        actions["yellow"] = self.yellowPressed

        for action_name in compatibility.getInfoKeyActionNames():
            actions[action_name] = self.infoPressed

        # Round 130: "displayHelp" specifically is deliberately
        # skipped here -- it's the exact action name Enigma2's own
        # native help mechanism (HelpableScreen, mixed into this
        # class's own bases above) listens for internally. Binding it
        # here too, in this screen's own local ActionMap, would beat
        # HelpableScreen's own handler to it every time (a local
        # screen ActionMap always wins over a mixed-in base class's
        # own), meaning the physical HELP button would keep opening
        # this project's own custom help content and the native guide
        # would never actually be reachable -- defeating the entire
        # point of this round. Every OTHER spelling HELP_KEY_ACTIONS
        # covers (a handful of older/alternate keymap conventions)
        # still routes to infoPressed() (renamed from helpPressed() in
        # round 139) as a compatibility fallback,
        # in case a given image's own keymap uses one of those instead
        # of "displayHelp" for its own physical Help key.
        #
        # Round 156, per direct request/device log (OpenATV specifically
        # showed HELP opening this project's own guide instead of the
        # native one, matching EPG/INFO's own behaviour exactly): a
        # real device log confirmed "displayHelpLong" is registered on
        # the very same 'HelpActions' context, for the very same
        # physical HELP key, alongside "displayHelp" itself, on this
        # image -- it isn't a different image's own alternate primary
        # binding the way the other HELP_KEY_ACTIONS entries are, it's
        # a second action HelpableScreen's own native mechanism also
        # listens for on some images. Excluding only "displayHelp" left
        # this local ActionMap's own "displayHelpLong": infoPressed()
        # binding free to win the single HELP keypress on exactly the
        # images that fire both. Now excluded the same way.
        for action_name in compatibility.getHelpKeyActionNames():

            if action_name in ("displayHelp", "displayHelpLong"):

                continue

            actions[action_name] = self.infoPressed

        # LEFT/RIGHT double as a smaller seek step, per user feedback
        # after a real device test (docs/Claude_notes_build0005.txt).
        actions["left"] = self.seekBackwardShortPressed
        actions["right"] = self.seekForwardShortPressed

        # UP/DOWN: Internet Radio station navigation only (Build 0007
        # -- a no-op for local file playback, see upPressed()/
        # downPressed()).
        actions["up"] = self.upPressed
        actions["down"] = self.downPressed

        contexts = [
            "OkCancelActions",
            "ColorActions",
            "MediaPlayerActions",
            "InfobarActions",
            "InfobarSeekActions",
            "DirectionActions",
            "MenuActions",
            "InfoActions",
            "InfobarEPGActions",
            "HelpActions",
            "TeletextActions",
        ]

        # Round 130, per direct request (a pilot of the programmer-
        # feedback review's own item #1, tried on MainScreen first):
        # HelpableActionMap registers each action's own help text with
        # Enigma2's native per-screen HELP guide (Screens.HelpMenu.
        # HelpMenu) instead of this project's own custom GuideScreen.
        # Help text is keyed by HANDLER FUNCTION, not by literal
        # action name -- several action names above resolve to the
        # very same handler (e.g. every compatibility.getXxxKeyAction
        # Names() loop can bind more than one literal key to one
        # method), and they should all read the same short
        # description rather than needing one entry per literal name.
        help_text_by_handler = {
            self.okPressed: _("open the menu for the current view"),
            self.exitPressed: _("exit MediaPlayer3"),
            self.playPressed: _("play"),
            self.pausePressed: _("pause"),
            self.stopPressed: _("stop"),
            self.menuPressed: _("open settings"),
            self.pvrPressed: _("open the file browser"),
            self.nextTrackPressed: _("skip to the next track"),
            self.previousTrackPressed: _("skip to the previous track"),
            self.seekForwardPressed: _("seek forward"),
            self.seekBackwardPressed: _("seek backward"),
            self.seekForwardShortPressed: _("seek forward a short step"),
            self.seekBackwardShortPressed: _("seek backward a short step"),
            self.radioPressed: _("switch to internet radio"),
            self.activePanelPressed: _("switch between the player and information views"),
            self.infoPressed: _("show information about this screen"),
            self.upPressed: _("previous track/station"),
            self.downPressed: _("next track/station"),
            # Round 201: greenPressed() is now a single-purpose Source
            # button (matches PVR); redPressed() now offers both
            # add-to and remove-from a playlist, via a first choice
            # (see each one's own docstring).
            self.greenPressed: _("open the same source-selection menu as PVR"),
            self.redPressed: _("add the current track to a playlist, or remove it from one"),
            self.yellowPressed: _("show lyrics or episode description fullscreen"),
        }

        # Enigma2 versions differ on whether HelpableActionMap accepts
        # a LIST of contexts (a later addition -- see e.g. OpenViX#253
        # "HelpableActionMaps multiple contexts") or only a single
        # context string, per its own original docstring ("Note that
        # you can only use ONE context here!"). This project targets
        # several distributions (OpenATV/OpenPLi/OpenViX/OpenBH) whose
        # exact support for this isn't something to assume -- so this
        # is attempted, but never allowed to cost real functionality:
        # if it raises for any reason, every key still works exactly
        # as before via the plain ActionMap, just without the native
        # help text for this screen specifically.
        try:

            helpable_actions = {
                action_name: (handler, help_text_by_handler.get(handler, ""))
                for action_name, handler in actions.items()
            }

            self["actions"] = HelpableActionMap(self, contexts, helpable_actions, -1)

        except Exception as error:

            logger.warning(f"[MainScreen] HelpableActionMap unavailable, falling back to plain ActionMap: {error}")

            self["actions"] = ActionMap(contexts, actions, -1)

        self._applyUiSettings()

        self._updateDisplay()

        self._refresh_timer.start(1000, False)

        self._initialized = True

        self._log("Ready")

        self.onShown.append(self._onShown)

    # ------------------------------------------------------------------

    def _onShown(self) -> None:

        self._updateDisplay()

    # ------------------------------------------------------------------

    def _onRefreshTimer(self) -> None:
        """
        Periodic refresh (MAINSCREEN_SPEC.md "Screen Refresh", typical
        interval 1 second). Advances PlaybackController's cached
        position/duration (and, via that, Automatic Next Track) and
        redraws the display. A no-op cost when nothing is playing --
        PlaybackController.tick() itself already skips work in that
        case.
        """

        self._playback.tick()

        self._pollRecording()

        clock_text = time.strftime("%H:%M")

        self["clock_normal"].setText(clock_text)

        self["clock_active"].setText(clock_text)

        self._updateDisplay()

# End of Part 1
    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def _applyUiSettings(self) -> None:
        """
        Show/hide presentation widgets per the "User Interface"
        settings category (SETTINGSSCREEN_SPEC.md section 6). Called
        on open and again every time a child Screen closes, so a
        change made in SettingsScreen takes effect immediately without
        restarting MediaPlayer3.
        """

        self._show_progress_bar = bool(config_manager.get("ui.show_progress_bar", True))
        self._show_elapsed_time = bool(config_manager.get("ui.show_elapsed_time", True))
        self._show_remaining_time = bool(config_manager.get("ui.show_remaining_time", True))
        self._show_playback_state = bool(config_manager.get("ui.show_playback_state", True))

        self._setWidgetVisible(self["progressbar"], self._show_progress_bar)
        self._setWidgetVisible(self["elapsed"], self._show_elapsed_time)
        self._setWidgetVisible(self["remaining"], self._show_remaining_time)
        self._setWidgetVisible(self["status"], self._show_playback_state)

    # ------------------------------------------------------------------

    def _setWidgetVisible(self, widget, visible: bool) -> None:

        try:
            if visible:
                widget.show()
            else:
                widget.hide()

        except Exception as error:

            logger.verbose(f"[MainScreen] Unable to set widget visibility: {error}")

    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Front panel text (Round 254)
    # ------------------------------------------------------------------

    def _frontPanelIdleText(self) -> str:

        return get_version_string()

    def _frontPanelPlayingText(self) -> str:
        """
        Text for the receiver's front display: what is playing ("Artist -
        Title" or station / stream title), prefixed with a pause mark or
        REC while paused / recording.
        """

        text = " ".join(str(self["media"].getText() or "").split())

        if not text:
            return get_version_string()

        try:
            if self._playback.isPlayingStream():
                station = (self._last_radio_station or {}).get("name") or ""
                if station and station not in text:
                    text = f"{station}: {text}"
            else:
                artist = str((self._playback.getMetadata() or {}).get("artist") or "")
                if artist and artist != "Unknown" and artist not in text:
                    text = f"{artist} - {text}"
        except Exception:
            pass

        prefix = ""

        if recording_manager.isRecording():
            prefix = "REC "
        elif self._playback.isPaused():
            prefix = "|| "

        return prefix + text

    def _setFrontPanelText(self, text: str) -> None:
        """
        The front display of most receivers shows the screen title, so
        the title is kept equal to the front-panel text (changed only
        when it differs, this runs every second).
        """

        if text == getattr(self, "_front_panel_text", None):
            return

        self._front_panel_text = text

        try:
            self.setTitle(text)
        except Exception as error:
            logger.verbose(f"[MainScreen] Front panel title not set: {error}")

    def _updateDisplay(self) -> None:
        """
        Refresh MainScreen's display from PlaybackController's current
        state (MAINSCREEN_SPEC.md section 4).
        """

        logger.verbose("[MainScreen] UI refresh.")

        if not self._playback.hasMedia():

            self["media"].setText(_("No media selected"))

            self["meta"].setText("")

            self._statusbar.showReady()

            # Round 242: an episode download's progress also shows
            # when nothing is loaded.
            idle_download = recording_manager.getDownloadStatus()

            if idle_download["active"]:

                idle_percent = idle_download["percent"]

                self["status"].setText(
                    f"{self['status'].getText()}  DL "
                    + (f"{idle_percent}%" if idle_percent >= 0 else f"{idle_download['bytes'] // (1024 * 1024)} MB")
                )

            self["elapsed"].setText("--:--")
            self["remaining"].setText("--:--")
            self["progressbar"].setValue(0)
            self["queueposition"].setText("")
            self["playlist_list"].setList([])
            self["info_content"].setText("")

            self._updatePanelHighlighting()

            self._updateCoverArt(None)

            self._setFrontPanelText(self._frontPanelIdleText())

            return

        filename = self._playback.getCurrentFile()

        # Build 0006 -- real tag Title takes priority over the
        # filename, per PLAYBACKINFO_SPEC.md's Metadata Priority rules
        # (and per user feedback after a real device test: the
        # filename was always shown even when a Title tag existed).
        self["media"].setText(self._formatMediaLine(filename))

        self["meta"].setText(self._formatMetaLines())

        self._statusbar.showState(self._playback.getState(), filename)

        # Round 241: DL percentage while a podcast episode downloads.
        download_status = recording_manager.getDownloadStatus()

        if download_status["active"]:

            percent = download_status["percent"]

            self["status"].setText(
                f"{self['status'].getText()}  DL " + (f"{percent}%" if percent >= 0 else f"{download_status['bytes'] // (1024 * 1024)} MB")
            )

        # Round 240: REC marker while a radio recording runs.
        recording_status = recording_manager.getStatus()

        if recording_status["active"]:

            seconds = recording_status["elapsed"]

            self["status"].setText(
                f"REC {seconds // 3600:d}:{(seconds // 60) % 60:02d}:{seconds % 60:02d}  {recording_status['name']}"
            )

        self._setFrontPanelText(self._frontPanelPlayingText())

        self._updateCoverArt(filename)

        # Device test round 72 -- real bug found from a device log and
        # a direct user question ("käyttääkö aikanäyttö ja sanoitukset
        # gstreamer aikaa?"): checked lyrics first and confirmed they
        # already use getEstimatedElapsedTime() (round 10's own fix,
        # information_panel.py's own _buildLyricsPage() calls it
        # directly rather than using the elapsed value passed through
        # from here) -- lyrics were never affected. This elapsed/
        # remaining/progress-bar display, however, was still calling
        # getElapsedTime() directly, which round 71 confirmed can get
        # stuck at a stale GStreamer-reported value for the entire
        # remainder of a track once the tolerance check (round 71's
        # own fix stopped the STUCK value from ending the track early,
        # but never touched this separate display path) accepts it --
        # and once accepted, it stays accepted every subsequent tick
        # too, since the tolerance check only guards against a reading
        # running too far AHEAD of the estimate, not one that's simply
        # stopped advancing while the estimate keeps climbing past it.
        # display_elapsed mirrors getEstimatedElapsedTime()'s own
        # fallback behaviour (raw elapsed when no estimate is
        # available yet) so this never behaves worse than before this
        # round in that edge case.
        display_elapsed = self._playback.getEstimatedElapsedTime()

        elapsed = self._playback.getElapsedTime()
        duration = self._playback.getDuration()

        self["elapsed"].setText(self._formatTime(display_elapsed))

        # Build 0008, device test round 7 -- "remaining" always shows
        # actual time remaining now. Build 0007's favorites-view
        # special case (showing the track's position within the
        # current list here instead, e.g. "7/14") was removed per
        # user feedback: the queueposition widget below already shows
        # this, making it here redundant ("Alhaalla lukee oikein
        # kokonaisaika ja kappalemäärä, joten jäljellä olevan ajan
        # kohdalla ei tarvitsisi lukea kappalemäärää").
        if duration is not None and display_elapsed is not None:

            self["remaining"].setText(self._formatTime(max(0, duration - display_elapsed)))

        else:

            self["remaining"].setText("--:--")

        # Device test round 72 -- computed from display_elapsed
        # directly rather than calling getProgress() (which still
        # uses the raw, potentially-stuck position internally), for
        # the same reason as the elapsed/remaining text above.
        if display_elapsed is not None and duration:

            progress = max(0.0, min(1.0, display_elapsed / duration))

        else:

            progress = None

        self["progressbar"].setValue(int(progress * 100) if progress is not None else 0)

        self["queueposition"].setText(self._formatQueuePosition(duration))

        self._updatePlaylistPanel()

        self._updateInformationPanel(filename, elapsed, duration)

        self._updatePanelHighlighting()

        logger.verbose(
            "[MainScreen] Progress bar update\n\nElapsed: %s\n\nRemaining: %s\n\nProgress: %s\n",
            self._formatTime(display_elapsed),
            self._formatTime(duration - display_elapsed) if duration is not None and display_elapsed is not None else "--:--",
            f"{int(progress * 100)}%" if progress is not None else "Unknown",
        )

    # ------------------------------------------------------------------

    def _updatePlaylistPanel(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md "Playlist Panel" -- replaces
        Build 0008's static queue_preview text (just "Previous"/"Next"
        names) with a real MenuList showing Previous/Current/Next, the
        current item highlighted.

        Also records, in self._playlist_panel_indices, which absolute
        PlaybackQueue index (local) or radio-list index (streaming)
        each displayed entry corresponds to -- okPressed() needs this
        to jump to the right place when the Playlist Panel is active
        and the user selects something other than the current item.
        """

        self._playlist_panel_is_radio = self._playback.isPlayingStream()

        if self._playlist_panel_is_radio:

            entries = []

            self._playlist_panel_indices = []

            current_position_in_list = None

            if self._radio_list and 0 <= self._radio_index < len(self._radio_list):

                if self._radio_index > 0:

                    entries.append(self._radio_list[self._radio_index - 1].get("name", "--"))

                    self._playlist_panel_indices.append(self._radio_index - 1)

                current_position_in_list = len(entries)

                entries.append(self._radio_list[self._radio_index].get("name", "--"))

                self._playlist_panel_indices.append(self._radio_index)

                if self._radio_index + 1 < len(self._radio_list):

                    entries.append(self._radio_list[self._radio_index + 1].get("name", "--"))

                    self._playlist_panel_indices.append(self._radio_index + 1)

            self["playlist_list"].setList(entries)

            if current_position_in_list is not None:

                self._moveListToIndex(self["playlist_list"], current_position_in_list)

            return

        previous_file, next_file = self._playback.getAdjacentFiles()

        current_file = self._playback.getCurrentFile()

        current_queue_index = self._playback.getQueuePosition() - 1

        entries = []

        self._playlist_panel_indices = []

        current_position_in_list = None

        if previous_file:

            entries.append(self._basenameWithoutExtension(previous_file))

            self._playlist_panel_indices.append(current_queue_index - 1)

        if current_file:

            current_position_in_list = len(entries)

            entries.append(self._basenameWithoutExtension(current_file))

            self._playlist_panel_indices.append(current_queue_index)

        if next_file:

            entries.append(self._basenameWithoutExtension(next_file))

            self._playlist_panel_indices.append(current_queue_index + 1)

        self["playlist_list"].setList(entries)

        if current_position_in_list is not None:

            self._moveListToIndex(self["playlist_list"], current_position_in_list)

    # ------------------------------------------------------------------

    def _moveListToIndex(self, widget, target_index: int) -> None:
        """
        Moves `widget`'s selection to `target_index` using only
        up()/down() -- the most basic list-navigation primitives,
        universally supported by every Enigma2 MenuList/List
        implementation across every supported image, unlike
        moveToIndex() (not available in at least one tested
        environment). Fine performance-wise here since
        playlist_list never holds more than 3 entries
        (Previous/Current/Next).
        """

        current = widget.getSelectedIndex()

        if current is None:
            return

        while current < target_index:

            widget.down()

            current += 1

        while current > target_index:

            widget.up()

            current -= 1

    # ------------------------------------------------------------------

    def _playSelectedPlaylistEntry(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md "Playlist Panel" -- OK while
        the Playlist Panel is active: "The selected entry immediately
        becomes the new PlaybackQueue position. Playback continues
        normally through the remaining playlist." Uses
        self._playlist_panel_indices (populated by
        _updatePlaylistPanel()) to map the MenuList's current
        selection back to an absolute queue/radio-list index.
        """

        selected_position = self["playlist_list"].getSelectedIndex()

        if selected_position is None or not (0 <= selected_position < len(self._playlist_panel_indices)):
            return

        target_index = self._playlist_panel_indices[selected_position]

        if self._playlist_panel_is_radio:

            if not (0 <= target_index < len(self._radio_list)):
                return

            # Build 0009, device test round 3: a real device log and
            # screenshot showed selecting an entry here correctly
            # showed "Omat" briefly, then flipped to "Playlist:
            # favorites" (empty, stuck) -- traced to this call
            # omitting list_name, which made playRadioStation() fall
            # back to reading cfg.radio.navigation_mode's raw value
            # ("favorites"/"history", a MODE selector) and treating it
            # as if it were an actual favorite list's NAME. There is
            # no favorite list literally named "favorites", so that
            # always produced an empty list. Passing list_name
            # explicitly keeps the actual active list (e.g. "Omat").
            self.playRadioStation(self._radio_list[target_index], list_name=self._radio_list_name)

            return

        if self._playback.jumpToQueueIndex(target_index):

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Unable to play selected track"))

    # ------------------------------------------------------------------

    def _switchActivePlaylist(self, direction: int) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md "Playlist Panel" -- LEFT/RIGHT
        while the Playlist Panel is active switches the active
        playlist/radio list, reusing the exact same underlying
        mechanism the Player Panel's own LEFT/RIGHT used for this in
        Build 0008 (_switchRadioList()/_cycleLocalPlaylist()) -- only
        the panel that owns triggering it has changed.
        """

        if self._playback.isPlayingStream():

            self._switchRadioList(direction)

        else:

            self._cycleLocalPlaylist(direction)

    # ------------------------------------------------------------------

    def _basenameWithoutExtension(self, filepath: str) -> str:

        return os.path.splitext(os.path.basename(filepath))[0]

    # ------------------------------------------------------------------

    def _updateInformationPanel(self, filename, elapsed, duration) -> None:
        """
        Build 0009, INFORMATION_PANEL_SPEC.md -- replaces Build 0008's
        fixed Lyrics/Metadata/Codec cycle (_info_view, TEXT-driven)
        with InformationPanel's dynamically-built page list, which
        also covers Internet Radio (Radio EPG/Now Playing/Station)
        that the old fixed cycle never did.

        Round 93, per direct request -- Lyrics specifically now
        renders through the lyrics_line_N multi-widget stack instead
        of the plain info_content Label, whenever a live-windowed
        lyrics page is active (see InformationPanel.
        getCurrentLyricsWindowData()'s own docstring for exactly when
        that is). Every other page (Metadata/Codec/Radio EPG/static
        lyrics text/...) is unaffected -- info_content keeps rendering
        them exactly as before.
        """

        station = self._radio_list[self._radio_index] if (
            self._playback.isPlayingStream() and self._radio_list and 0 <= self._radio_index < len(self._radio_list)
        ) else None

        self._information_panel.refresh(self._playback, filename, elapsed, duration, station=station)

        self._updateYellowHint()

        # Round 148: requests exactly as many lines as this instance's
        # own active row set (self._lyrics_window_rows, already
        # variant-aware -- shrunk to 7 for test_skin per the direct
        # request below), not the shared 13-row class constant every
        # variant used to be given regardless. _showLyricsWindow()/
        # _hideLyricsWindow() already iterated self._lyrics_window_rows
        # directly (confirmed by reading both before touching this),
        # so this was the one remaining place still asking the manager
        # for more lines than test_skin's own window can ever display.
        lyrics_window = self._information_panel.getCurrentLyricsWindowData(len(self._lyrics_window_rows))

        if lyrics_window is not None:

            self["info_content"].hide()

            self._showLyricsWindow(lyrics_window)

        else:

            self._hideLyricsWindow()

            self["info_content"].show()

            self["info_content"].setText(self._information_panel.getCurrentContent())

    # ------------------------------------------------------------------

    def _showLyricsWindow(self, lyrics_window: dict) -> None:
        """
        Populates and shows the lyrics_line_N widgets from a
        structured window (LyricsManager.getScrollWindowData()'s own
        return shape). The "current" line always lands on the same
        row (LYRICS_CURRENT_ROW_INDEX) by construction (see
        getScrollWindowData()'s own padding behaviour), so which row
        is bigger/bold is fixed at skin-build time -- except for one
        case a static skin can't express: unsynchronized (.txt/
        embedded) lyrics must NOT get the enlarged tiers at all
        ("fonttia ei suurenneta kun ajoitus ei ole tiedossa", per
        direct request), even though they use this exact same
        centered window. Handled with a real runtime font change
        (gFont(), not just setText()) -- every row forced to the
        normal tier's own size/family when unsynchronized, restored
        to its own baked-in tier otherwise, using
        self._lyrics_font_family/self._lyrics_font_scale stashed by
        _buildSkin() so the runtime font matches exactly what the
        skin itself would have baked in.
        """

        lines = lyrics_window["lines"]

        synchronized = lyrics_window["synchronized"]

        _normal_height, normal_size, normal_bold = self._lyrics_window_rows[0]

        for row_index, (_row_height, row_font_size, row_bold) in enumerate(self._lyrics_window_rows):

            widget = self[f"lyrics_line_{row_index}"]

            widget.setText(lines[row_index] if row_index < len(lines) else "")

            effective_size, effective_bold = (row_font_size, row_bold) if synchronized else (normal_size, normal_bold)

            if widget.instance is not None:

                family = "Bold" if effective_bold else self._lyrics_font_family

                widget.instance.setFont(gFont(family, max(10, int(effective_size * self._lyrics_font_scale))))

            widget.show()

    # ------------------------------------------------------------------

    def _hideLyricsWindow(self) -> None:

        for row_index in range(len(self._lyrics_window_rows)):

            self[f"lyrics_line_{row_index}"].hide()

    # ------------------------------------------------------------------

    def activePanelPressed(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md "Remote Control" -- EPG/INFO
        cycles the active panel. Replaces Build 0008's INFO (view-mode
        toggle) and TEXT (info-view cycle) entirely; both are gone.

        Build 0010, device test round 23: the Playlist Panel is now
        skipped for every source, not just Internet Radio (Build 0009,
        device test round 9, kept below) -- "Riittaa, etta vaihtaa
        aktiivista otsaketta vain soitin-nakyman ja tiedot-nakyman
        valilla, kun ok-napilla paasee takaisin edelliseen toimintoon."
        Player <-> Information is now the whole cycle, for every
        source. playlist_list/playlist_title keep updating in the
        background regardless (_updatePlaylistPanel() doesn't check
        which panel is active) -- only reachability via this key
        changes, same as it already didn't change for radio.

        Build 0009, device test round 9 (radio-only reasoning, now
        generalised above): while streaming Internet Radio, the
        Playlist Panel was skipped in this cycle per user request
        ("Laitetaan Player tilassa sivunuolilla suosikkilistan vaihto
        ja poistetaan kokonaan siirtyminen playlist tilaan
        radiokanavilla.") -- LEFT/RIGHT in the Player Panel covers what
        the Playlist Panel offered for radio anyway (switching
        favorite lists), and seeking never applied to a live stream
        regardless.

        Reuses _isDebounced() (Build 0008, device test round 8): a
        device log showed INFO firing on both the Make and Break
        hardware events on at least one remote -- the same guard
        applies here since EPG/INFO is the same physical key.
        """

        logger.verbose("[MainScreen] BLUE pressed (panel switch).")

        if self._isDebounced("active_panel"):

            logger.verbose("[MainScreen] EPG/INFO debounced (fired twice for the same physical press).")

            return

        # 1.4.010, per direct request: BLUE no longer switches the active panel (the Information
        # panel's own "active" background image is gone); it cycles the pages of the Information
        # panel (lyrics, metadata, codec, EPG ...). The fullscreen view follows the same page.
        self._active_panel = "player"

        self._information_panel.switchPage(1)

        self._updateDisplay()

    # ------------------------------------------------------------------

    def _updatePanelHighlighting(self) -> None:
        """
        Marks whichever of player_title/playlist_title/info_title
        matches self._active_panel (MAINSCREEN_SPEC.md "Active
        Panels": "The active panel title is highlighted using the
        active selection colour provided by the current Enigma2
        skin").

        Build 0009, device test round 2: added a background-colour
        highlight per user request ("Otsikkorivilla voisi olla
        sininen tausta, kun on valittuna").

        Device test round 50: the actual highlight colouring moved
        from a pair of hide()/show()-toggled background rectangles
        per title into the background image itself (matching
        MusicLibraryScreen's own round 39 approach) -- see
        _decodeBackgroundImage() for the two-image swap this now
        triggers. Only Player and Information have their own "active"
        background variant so far (explicitly requested this round);
        Playlist reuses whichever of those two is currently shown,
        always in its own light/inactive header style in both -- a
        dedicated "Playlist active" third variant is real follow-up
        work, not built this round.

        Device test round 57: the "> " text marker (kept as of round
        50, above) removed after all -- it was causing titles to wrap
        onto two lines when selected, confirmed directly from a
        device screenshot. The background image's own colour already
        distinguishes the active panel without it.

        playlist_title also absorbs Build 0007's old "show the current
        playlist/folder/history name" behaviour (previously shown in
        the now-removed top-of-screen version banner, toggled by
        _view_mode -- see _getPlaylistLabel()) -- the Playlist Panel is
        the natural home for that now that it's always visible rather
        than only in a toggled "favorites view".
        """

        self._decodeBackgroundImage()

        # Device test round 57 -- the "> " markers removed from all
        # three panel titles: the background image's own colour
        # already distinguishes the active panel, and the marker's
        # extra characters were causing the title to wrap onto two
        # lines when selected (confirmed directly from the user's own
        # screenshot of the same issue on PodcastScreen).

        player_text = _("Player")

        self["player_title_normal"].setText(player_text)

        self["player_title_active"].setText(player_text)

        playlist_text = self._getPlaylistLabel()

        self["playlist_title_normal"].setText(playlist_text)

        self["playlist_title_active"].setText(playlist_text)

        info_text = self._information_panel.getCurrentTitle()

        self["info_title_normal"].setText(info_text)

        self["info_title_active"].setText(info_text)

        for panel_name, normal_name, active_name in (
            ("player", "player_title_normal", "player_title_active"),
            ("playlist", "playlist_title_normal", "playlist_title_active"),
            ("information", "info_title_normal", "info_title_active"),
            ("player", "app_branding_normal", "app_branding_active"),
            ("player", "clock_normal", "clock_active"),
        ):

            is_active = panel_name == self._active_panel

            try:
                self[normal_name].hide() if is_active else self[normal_name].show()

                self[active_name].show() if is_active else self[active_name].hide()

            except Exception as error:

                logger.verbose(f"[MainScreen] Unable to set panel title visibility: {error}")

    # ------------------------------------------------------------------

    def _getPlaylistLabel(self) -> str:
        """
        Returns "Playlist" on its own, or "Playlist: <name>" when a
        specific playlist/folder/radio list is active -- folded in
        from Build 0007's _updateTopLabel() (see this file's own
        change history), which used to show this in a now-removed
        top-of-screen banner instead.
        """

        if not self._playback.hasMedia():
            return _("Playlist")

        if self._playback.isPlayingStream():

            list_label = _("History") if self._radio_list_name == "history" else self._radio_list_name

            return f"{_('Playlist')}: {list_label}" if list_label else _("Playlist")

        if self._current_local_playlist_name:

            return f"{_('Playlist')}: {self._current_local_playlist_name}"

        filename = self._playback.getCurrentFile()

        folder_name = os.path.basename(os.path.dirname(filename)) if filename else ""

        return f"{_('Playlist')}: {folder_name}" if folder_name else _("Playlist")

    # ------------------------------------------------------------------

    def _formatPositionCount(self) -> str:
        """
        Return "N/M" (1-based position / total count) within the
        current queue or radio list, for the favorites view's
        remaining-time position (Build 0007).
        """

        if self._playback.isPlayingStream():

            if not self._radio_list:

                return "--/--"

            return f"{self._radio_index + 1}/{len(self._radio_list)}"

        size = self._playback.getQueueSize()

        if size <= 0:

            return "--/--"

        return f"{self._playback.getQueuePosition()}/{size}"

    # ------------------------------------------------------------------

    def _formatMetaLines(self) -> str:
        """
        Build 0010, device test round 23 -- top box, now up to two
        lines (the box itself grew to fit both -- see _buildSkin()):

        - Radio: station name, empty second line ("kanavan nimi,
          albumin kohta tyhjaksi").
        - Podcast: the podcast's own show name, empty second line
          ("podcastin nimi").
        - Local file: Artist on line 1, Album on line 2 -- previously
          a single "Artist - Album" line; split apart and Album moved
          onto the box's new second line per direct request.

        Replaces _formatArtistAlbum() (Build 0009) entirely -- that
        method's own radio branch (Now Playing/programme/station-name
        fallback chain) still exists, just relocated to
        _formatMediaLine() below, since the *content* didn't change,
        only which box shows it.
        """

        if self._playback.isPlayingStream():

            station = (
                self._radio_list[self._radio_index]
                if self._radio_list and 0 <= self._radio_index < len(self._radio_list)
                else None
            )

            return station.get("name", "") if station is not None else ""

        # Round 232, per direct request ("ylimpänä podcastin nimi ja
        # sen alla jakson nimi"): an episode played directly from the
        # Podcasts screen (not via a playlist) has no playlist track
        # to read the show name from -- the remembered episode info
        # (PodcastManager.rememberEpisode) covers that case.
        episode_info = podcast_manager.getEpisodeInfo(self._playback.getCurrentFile())

        if episode_info and episode_info.get("podcast"):

            return episode_info["podcast"]

        if self._last_source_screen == "podcast":

            track = self._lookupCurrentPlaylistTrack()

            podcast_title = track.get("artist", "") if track else ""

            return podcast_title if podcast_title and podcast_title != "Unknown" else ""

        metadata = self._playback.getMetadata()

        if metadata is None:

            return f"{_('Unknown Artist')}\n{_('Unknown Album')}"

        artist = metadata.get("artist", "Unknown")

        album = metadata.get("album", "Unknown")

        return f"{artist}\n{album}"

    # ------------------------------------------------------------------

    def _epgInfo(self, station):
        """
        1.5.000: (now_playing, programme) for the media line. Stations with a web provider
        (Bauer, Yle) are looked up in a background thread (up to 8 s of network wait before);
        the last known answer is shown meanwhile. Other stations read the stream's own tags
        directly as before.
        """

        empty = {"available": False}

        if not epg_manager.usesNetwork(station):

            try:
                now_playing = epg_manager.getNowPlaying(station)
            except Exception as error:
                logger.verbose(f"[MainScreen] Now-playing lookup failed for media line: {error}")
                now_playing = empty

            try:
                programme = epg_manager.getCurrentProgramme(station)
            except Exception as error:
                logger.verbose(f"[MainScreen] Current-programme lookup failed for media line: {error}")
                programme = None

            return now_playing, programme

        cache = self.__dict__.setdefault("_epg_cache", {})
        pending = self.__dict__.setdefault("_epg_pending", set())

        key = station.get("stationuuid") or station.get("name") or ""

        entry = cache.get(key)

        if (entry is None or time.monotonic() - entry[0] > 15) and key not in pending:

            pending.add(key)

            def work(stop):
                try:
                    now_playing = epg_manager.getNowPlaying(station)
                except Exception:
                    now_playing = empty
                try:
                    programme = epg_manager.getCurrentProgramme(station)
                except Exception:
                    programme = None
                return now_playing, programme

            def done(result, error):
                pending.discard(key)
                if result is not None and error is None:
                    changed = entry is None or result != entry[1:]
                    cache[key] = (time.monotonic(),) + tuple(result)
                    if changed:
                        self._updateDisplay()

            background_tasks.start("", work, done, key="epg:" + key)

        if entry is None:
            return empty, None

        return entry[1], entry[2]

    # ------------------------------------------------------------------

    def _formatMediaLine(self, filename) -> str:
        """
        Build 0010, device test round 23 -- second box, one line:

        - Radio: Now Playing info (station's live stream metadata),
          falling back to the current programme title, then the bare
          station name -- unchanged content from Build 0009's own
          _formatArtistAlbum(), just relocated here (see that
          method's replacement, _formatMetaLines(), for the fuller
          history of this fallback chain).
        - Podcast: the episode's own title, with the "(Podcast)"
          suffix _addEpisodeToPlaylist() stores it with (for the
          Playlist/BrowserScreen views, unaffected) stripped back off
          for this specific display.
        - Local file: the track's Title tag (unchanged from Build
          0006's own _formatTitle(), which this replaces).
        """

        if self._playback.isPlayingStream():

            station = (
                self._radio_list[self._radio_index]
                if self._radio_list and 0 <= self._radio_index < len(self._radio_list)
                else None
            )

            if station is None:
                return ""

            now_playing, programme = self._epgInfo(station)

            if now_playing.get("available"):

                return epg_manager.formatNowPlaying(now_playing)

            if programme and programme.get("title"):

                return programme["title"]

            return station.get("name", "")

        episode_info = podcast_manager.getEpisodeInfo(filename)

        if episode_info and episode_info.get("title"):

            return episode_info["title"]

        if self._last_source_screen == "podcast":

            track = self._lookupCurrentPlaylistTrack()

            if track:

                title = track.get("title", "")

                suffix = f" ({_('Podcast')})"

                if title.endswith(suffix):

                    title = title[: -len(suffix)]

                return title or "Unknown"

        if not filename:
            return "Unknown"

        metadata = self._playback.getMetadata()

        if metadata is not None:

            title = metadata.get("title", "Unknown")

            if title and title != "Unknown":
                return title

        return os.path.basename(filename)

    # ------------------------------------------------------------------

    def _lookupCurrentPlaylistTrack(self):
        """
        Build 0010, device test round 23 -- finds the currently
        playing file's own stored track dict (title/artist) within
        the current working playlist, if any. Needed because
        playlist_manager.generatePlaybackQueue() only ever hands
        PlaybackController bare paths (see that method's own
        docstring) -- once something is actually playing, the richer
        per-track data (a podcast episode's own show name, stored via
        addTrack()'s artist=) would otherwise be unreachable. Returns
        None if there's no current working playlist, or the currently
        playing path isn't found in it (e.g. the playlist changed
        since playback started).
        """

        if not self._current_local_playlist_name:
            return None

        filename = self._playback.getCurrentFile()

        if not filename:
            return None

        tracks = playlist_manager.loadPlaylist(self._current_local_playlist_name)

        return next((track for track in tracks if track.get("path") == filename), None)

    # ------------------------------------------------------------------

    def _formatQueuePosition(self, duration=None) -> str:
        """
        Return "MM:SS   Track N / M" for the current Playback Queue
        (total duration shown before the track text, per user
        feedback after a real device test), or just "MM:SS" / "" when
        there is no queue (single-file playback outside a queue).
        """

        duration_text = self._formatTime(duration) if duration is not None else None

        size = self._playback.getQueueSize()

        if size <= 0:
            return duration_text or ""

        track_text = f"Track {self._playback.getQueuePosition()} / {size}"

        if duration_text is None:
            return track_text

        return f"{duration_text}   {track_text}"

    # ------------------------------------------------------------------

    def _updateCoverArt(self, filename) -> None:
        """
        Show artwork for `filename` in the small "cover" widget,
        following BUILD_0006_PLAN.md's "Artwork loading priority":

            1. Embedded artwork (from PlaybackController's cached
               metadata -- ID3 APIC / FLAC PICTURE block)
            2. cover.jpg / cover.png / folder.jpg / folder.png in the
               file's directory
            3. Default MediaPlayer3 artwork (always bundled, so
               something is always shown once media is playing)

        Cached per *file* rather than per directory (Build 0006 --
        embedded artwork can differ track to track within the same
        directory, unlike a shared cover.jpg); only re-resolves
        artwork when the file actually changed since the last call.

        Requested after real device tests (Build 0005): the box's own
        generic audio-playback background showed through MainScreen's
        window (fixed by making MainScreen fullscreen), and the
        initial cover art implementation only showed a zoomed,
        unscaled top-left crop of the image (fixed by scaling via
        ePicLoad). The cover widget is a modest corner square,
        positioned so no text widget overlaps it -- the same layout
        approach YampMusicPlayer's and OpenPli MediaPlayer's own
        coverArt widgets use (both checked per user request; see
        docs/Claude_notes_build0005.txt). Scaling/decoding uses
        ePicLoad, which runs asynchronously -- the actual widget
        update happens in _onCoverArtDecoded() once decoding
        completes.
        """

        if filename == self._cover_file:
            return

        self._cover_file = filename

        if not filename:

            # Build 0009, device test round 2 -- previously hid the
            # cover widget entirely here, leaving it blank at startup
            # before anything has played yet: "Favicon kohdalla voi
            # aina olla jokin kuva, nyt on aloituksessa tyhjä." Falls
            # through to the same default-artwork logic used below
            # when a file is playing but has no other artwork, instead
            # of returning early.
            if os.path.exists(DEFAULT_ARTWORK_PATH):

                logger.verbose("[MainScreen] Artwork source: default artwork (no media)\n")

                self._cover_art_path = DEFAULT_ARTWORK_PATH

                self._decodeCoverArt(DEFAULT_ARTWORK_PATH)

            else:

                self._cover_art_path = None

                self["cover"].hide()

            return

        artwork_path = None
        source = None

        if self._playback.isPlayingStream():

            artwork_path = self._resolveStationFavicon()

            source = "station favicon"

        else:

            artwork_path = self._resolveEmbeddedArtworkFile()

            source = "embedded artwork"

            if artwork_path is None:

                artwork_path = self._findFolderCoverArt(os.path.dirname(filename))

                source = "folder artwork"

        if artwork_path is None:

            artwork_path = DEFAULT_ARTWORK_PATH if os.path.exists(DEFAULT_ARTWORK_PATH) else None

            source = "default artwork"

        if artwork_path is None:

            self._log("Artwork unavailable: no embedded, folder or default artwork found.")

            self._cover_art_path = None

            self["cover"].hide()

            return

        logger.verbose(f"[MainScreen] Artwork source: {source}\n\nPath: {artwork_path}\n")

        self._cover_art_path = artwork_path

        self._decodeCoverArt(artwork_path)

    # ------------------------------------------------------------------

    def _resolveStationFavicon(self):
        """
        Return the current radio station's favicon (downloaded/cached
        by InternetRadioManager -- MainScreen never makes HTTP
        requests itself), or None if there is no favicon URL or the
        download failed (Build 0007, device test round 3).
        """

        if not self._last_radio_station:
            return None

        favicon_url = self._last_radio_station.get("favicon")

        if not favicon_url:
            return None

        return internetradio_manager.downloadFavicon(favicon_url)

    # ------------------------------------------------------------------

    def _resolveEmbeddedArtworkFile(self):
        """
        Write the current track's embedded artwork (if any) to
        CACHE_PATH and return its path, or None if there is none.
        ePicLoad needs a filesystem path, not raw bytes.
        """

        artwork = self._playback.getEmbeddedArtwork()

        if artwork is None:
            return None

        mime_type, image_bytes = artwork

        if not image_bytes:
            return None

        extension = ".png" if "png" in (mime_type or "") else ".jpg"

        cache_file = os.path.join(CACHE_PATH, f"embedded_cover{extension}")

        try:
            os.makedirs(CACHE_PATH, exist_ok=True)

            with open(cache_file, "wb") as handle:

                handle.write(image_bytes)

            return cache_file

        except OSError as error:

            logger.verbose(f"[MainScreen] Unable to cache embedded artwork: {error}")

            return None

    # ------------------------------------------------------------------

    def _findFolderCoverArt(self, directory):
        """
        Return the path to cover.jpg/cover.png/folder.jpg/folder.png
        in `directory`, or None if none exist.
        """

        if not directory:
            return None

        try:
            entries = {entry.lower(): entry for entry in os.listdir(directory)}

            for candidate in self.COVER_ART_FILENAMES:

                if candidate in entries:

                    return os.path.join(directory, entries[candidate])

        except OSError as error:

            logger.verbose(f"[MainScreen] Unable to scan for cover art: {error}")

        return None

    # ------------------------------------------------------------------

    def _decodeCoverArt(self, artwork_path: str) -> None:
        """
        Build 0009, device test round 5: a device log showed the very
        first call here (during __init__, before anything has played
        yet -- the "show default artwork at startup" fix) failing with
        "'NoneType' object has no attribute 'size'", while every later
        call for the same file succeeded. Traced to a race:
        self["cover"].instance is None until Enigma2 has actually
        applied the skin to this screen, which hasn't happened yet
        the moment __init__ itself calls this.

        Build 0009, device test round 6: the first attempt at fixing
        this (deferring via self.onLayoutFinish.append(a lambda)) is
        the prime suspect for a full plugin startup crash a device log
        showed immediately after -- "TypeError: exec() arg 1 must be a
        string, bytes or code object" inside Enigma2's own
        Screen.createGUIScreen(), triggered by dialog.applySkin()
        during session.open(MainScreen), i.e. exactly where a screen's
        onLayoutFinish entries get processed. Nothing else changed
        that round touches screen/skin lifecycle at all -- every other
        change was pure information_panel.py logic. Not proven beyond
        doubt without Enigma2's own source at that exact line, but
        strong enough circumstantial evidence to stop using
        onLayoutFinish for this rather than risk a repeat. Replaced
        with a short one-shot eTimer retry instead -- the same
        eTimer-based deferral mechanism this class already uses safely
        for _refresh_timer, so this reuses a pattern already confirmed
        working on real hardware rather than reaching for a second
        unverified API in a row.
        """

        if self["cover"].instance is None:

            logger.verbose(f"[MainScreen] Cover widget not ready yet, retrying decode of {artwork_path} shortly.")

            retry_timer = eTimer()

            retry_timer.callback.append(lambda: self._decodeCoverArt(artwork_path))

            retry_timer.start(100, True)

            self._pending_cover_retry_timer = retry_timer

            return

        # Round 250: ePicLoad rejects startDecode() while a previous
        # decode is still running (device log: two station changes within
        # milliseconds left the cover empty). Remember the newest request
        # and run it when the running decode finishes.
        if time.time() - getattr(self, "_cover_decode_started", 0.0) < 3.0:

            self._cover_decode_pending = artwork_path

            return

        try:
            widget_size = self["cover"].instance.size()

            width, height = widget_size.width(), widget_size.height()

            aspect = AVSwitch().getFramebufferScale()

            # setPara(width, height, aspect_x, aspect_y, useCache,
            # scale_mode, background_color). This exact tuple shape
            # and scale_mode=1 (aspect-ratio-corrected scaling) come
            # from a confirmed-working reference implementation
            # (YampMusicPlayer / OpenPli MediaPlayer's own coverArt
            # Pixmap, checked per user request -- see
            # docs/Claude_notes_build0005.txt) rather than a guess.
            self._picload.setPara((width, height, aspect[0], aspect[1], False, 1, "#00000000"))

            if self._picload.startDecode(artwork_path) != 0:
                raise RuntimeError("startDecode() reported failure")

            self._cover_decode_started = time.time()

            self._cover_retry_count = 0

        except Exception as error:

            logger.verbose(f"[MainScreen] Unable to decode cover art {artwork_path}: {error}")

            if "startDecode" in str(error):

                self._scheduleCoverRetry(artwork_path)

            else:

                self["cover"].hide()

    # ------------------------------------------------------------------

    def _scheduleCoverRetry(self, artwork_path: str) -> None:
        """Round 251: (re)try a cover decode shortly, a few times at most."""

        count = getattr(self, "_cover_retry_count", 0)

        if count >= 8:

            self._cover_retry_count = 0

            self["cover"].hide()

            return

        self._cover_retry_count = count + 1

        self._cover_decode_pending = artwork_path

        try:
            timer = eTimer()
            timer.callback.append(self._runPendingCoverDecode)
            timer.start(200, True)
            self._cover_retry_timer = timer
        except Exception:
            self._cover_decode_pending = None

    def _runPendingCoverDecode(self) -> None:

        path = getattr(self, "_cover_decode_pending", None)

        self._cover_decode_pending = None

        if path:
            self._decodeCoverArt(path)

    def _onCoverArtDecoded(self, picture_info=None) -> None:
        """
        ePicLoad callback: fires once decoding (started in
        _decodeCoverArt()) completes.
        """

        self._cover_decode_started = 0.0

        pending = getattr(self, "_cover_decode_pending", None)

        self._cover_decode_pending = None

        if pending:

            # ePicLoad refuses a new startDecode() until the finished
            # result has been collected with getData() (device log
            # 1.3.013: every later decode failed). Collect and discard
            # it, then start the newer decode a moment later.
            try:
                self._picload.getData()
            except Exception:
                pass

            self._scheduleCoverRetry(pending)

            return

        try:
            pixmap = self._picload.getData()

            if pixmap is None:

                self["cover"].hide()

                return

            self["cover"].instance.setPixmap(pixmap)

            self["cover"].show()

            self._log(f"Cover art loaded: {self._cover_file}")

        except Exception as error:

            logger.verbose(f"[MainScreen] Cover art decode callback failed: {error}")

            self["cover"].hide()

    # ------------------------------------------------------------------

    def _decodeBackgroundImage(self) -> None:
        """
        Device test round 50 -- picks which of the two background
        images (mainscreen_player_active.png / mainscreen_info_
        active.png) matches self._active_panel and decodes it via
        ePicLoad, exactly like _decodeCoverArt() above (same widget-
        not-ready retry via a one-shot eTimer, same setPara() tuple
        shape/scale_mode) -- MusicLibraryScreen's own rounds 36-38
        confirmed a static Pixmap pixmap= attribute doesn't scale a
        mismatched source image at all, only ePicLoad does.

        Round 49's own version decoded unconditionally on every call;
        this method is called from _updatePanelHighlighting(), which
        runs from the 1-second refresh timer (_updateDisplay()) as
        well as on every actual panel switch -- decoding on every one
        of those calls would re-run ePicLoad needlessly every second.
        Cached per state now, mirroring MusicLibraryScreen's own
        self._background_pixmap_cache exactly (round 39): only
        actually decodes the first time a given state is needed,
        applies instantly from cache afterwards. Only "player" and
        "info" have their own image; "playlist" (no dedicated variant
        yet, explicitly out of scope this round) falls back to
        whichever image "player" uses.

        Device test round 64 -- now resolves variant/tier through the
        same machinery as every other converted screen
        (MAINSCREEN_SKIN_PALETTES, _resolveMainScreenSkinVariant(),
        _resolveMainScreenResolutionTier()), replacing the round-49/50
        hardcoded "light"/"hd" path. Dark palette colours are
        MusicLibraryScreen's own exact values, not re-derived.
        """

        target_state = "info" if self._active_panel == "information" else "player"

        if target_state in self._background_pixmap_cache:

            if self["background"].instance is not None:

                self["background"].instance.setPixmap(self._background_pixmap_cache[target_state])

                self["background"].show()

            return

        # Device test round 62 -- real bug found from a device log: a
        # slow decode (observed taking over a second on real hardware,
        # likely worsened by a concurrent "gAccel alloc failed" the
        # same log showed) left this method's own cache check above
        # still empty when the 1-second refresh timer's own next call
        # to _updatePanelHighlighting() arrived, so it tried to
        # startDecode() the SAME image a second time on the same
        # ePicLoad instance -- confirmed directly in the log as
        # "startDecode() reported failure" immediately after "thread
        # running" for the first, still-in-flight decode. ePicLoad
        # only supports one decode at a time per instance; this guard
        # simply skips starting a new one while one is already
        # running, and the next 1-second tick (or the callback itself)
        # will naturally retry once it's free.
        if getattr(self, "_background_decode_in_progress", False):
            return

        if self["background"].instance is None:

            logger.verbose("[MainScreen] background widget not ready yet, retrying decode shortly.")

            retry_timer = eTimer()

            retry_timer.callback.append(self._decodeBackgroundImage)

            retry_timer.start(100, True)

            self._pending_background_retry_timer = retry_timer

            return

        image_path = resolve_skin_asset_path(
            self._skin_variant,
            _resolveMainScreenResolutionTier(self._screen_width),
            f"mainscreen_{target_state}_active.png",
        )

        self._pending_background_state = target_state

        try:
            width, height = self._screen_width, self._screen_height

            aspect = AVSwitch().getFramebufferScale()

            self._background_picload.setPara((width, height, aspect[0], aspect[1], False, 1, "#00000000"))

            self._background_decode_in_progress = True

            if self._background_picload.startDecode(image_path) != 0:
                raise RuntimeError("startDecode() reported failure")

        except Exception as error:

            self._background_decode_in_progress = False

            logger.verbose(f"[MainScreen] Unable to decode background image {image_path}: {error}")

    # ------------------------------------------------------------------

    def _onBackgroundImageDecoded(self, picture_info=None) -> None:

        # Device test round 62 -- cleared here, in a finally, so every
        # branch below (including the two early returns) reliably
        # clears it once the decode has genuinely finished -- see
        # _decodeBackgroundImage()'s own comment for what this flag
        # guards against.
        try:
            pixmap = self._background_picload.getData()

            if pixmap is None:
                return

            state = getattr(self, "_pending_background_state", None)

            if state is not None:

                self._background_pixmap_cache[state] = pixmap

            # The user may have switched panels again while this
            # decode was still in flight -- only actually apply the
            # result if it's still the state currently wanted.
            target_state = "info" if self._active_panel == "information" else "player"

            if state != target_state:
                return

            self["background"].instance.setPixmap(pixmap)

            self["background"].show()

        except Exception as error:

            logger.verbose(f"[MainScreen] Unable to apply decoded background image: {error}")

        finally:

            self._background_decode_in_progress = False

    # ------------------------------------------------------------------

    def _formatTime(self, seconds) -> str:
        """
        Format `seconds` as "MM:SS", or "H:MM:SS" past one hour.
        Returns "--:--" for None (unknown).
        """

        if seconds is None:
            return "--:--"

        try:
            total_seconds = max(0, int(seconds))

        except (TypeError, ValueError):
            return "--:--"

        hours, remainder = divmod(total_seconds, 3600)
        minutes, secs = divmod(remainder, 60)

        if hours:
            return f"{hours:d}:{minutes:02d}:{secs:02d}"

        return f"{minutes:02d}:{secs:02d}"

    # ------------------------------------------------------------------
    # Remote Control Handlers (MAINSCREEN_SPEC.md section 6)
    # ------------------------------------------------------------------

    def okPressed(self) -> None:
        """
        Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu" --
        dispatches by active panel: Playlist Panel plays the selected
        entry, Player Panel with no media loaded yet still opens the
        startup chooser (unchanged, and reused directly by PVR -- see
        pvrPressed()). Player Panel WITH media loaded now opens a
        small action menu (Back / Stop-Resume / Cancel) instead of
        Build 0009's direct pause/resume/replay toggle -- the
        dedicated PAUSE key already covers pausing on its own
        (pausePressed(), bound separately), so OK no longer needs to.

        Round 99, per direct request: Player Panel WITH media loaded
        and Information Panel now open the exact same unified menu
        (Back, Stop/Resume, Show lyrics fullscreen, Show cover art
        fullscreen, Cancel) -- see _openUnifiedActionMenu()'s own
        docstring, which replaces round 87's separate Information-only
        menu and this build's own separate Player-only menu.
        """

        logger.verbose("[MainScreen] OK pressed.")

        if self._active_panel == "playlist":

            self._playSelectedPlaylistEntry()

            return

        if self._active_panel == "information":

            self._openUnifiedActionMenu()

            return

        if not self._playback.hasMedia():

            self._openStartupChooser()

            return

        self._openUnifiedActionMenu()

    # ------------------------------------------------------------------

    def _openUnifiedActionMenu(self) -> None:
        """
        Round 99, per direct request: OK now opens the SAME menu from
        both the Player panel (with media loaded) and the Information
        panel -- Back, Stop/Resume, Show lyrics fullscreen, Show cover
        art fullscreen, Cancel -- rather than two different menus
        depending on which panel happened to be active. Replaces the
        previous _openPlayerActionMenu()/_openInformationMenu() pair
        (round 87's own Information-only menu, and Build 0010's own
        Player-only menu) with this one shared method, called from
        both of okPressed()'s own branches.

        Back/Stop-Resume (and the radio-only Clear history/Favorites
        items, round 9, unchanged) are only offered when self._playback.
        hasMedia() -- meaningless otherwise, and reachable this way
        when the Information panel is active before anything has ever
        played. Show lyrics/Show cover art fullscreen are always
        offered regardless -- both already show a plain "not
        available" message on their own when there's nothing to show
        (round 87), so offering them is never actually unsafe.
        """

        choices = []

        if self._playback.hasMedia():

            choices.append((_("Back"), "back"))

            if self._playback.isPlayingStream() and self._last_radio_station:

                choices.append((_("Clear history"), "clear_radio_history"))

                choices.append((_("Add to Favorites"), "add_to_favorites"))

                choices.append((_("Remove from Favorites"), "remove_from_favorites"))

                # Round 240, per direct request: radio recording.
                if recording_manager.isRecording():

                    choices.append((_("Stop recording"), "record_stop"))

                else:

                    choices.append((_("Start recording"), "record_start"))

                if self._playback.getTimeshiftDelay() > 3:

                    choices.append((_("Jump to live"), "timeshift_live"))

            current_path = self._playback.getCurrentFile() or ""

            if self._playback.isPlayingStream() or ("://" not in current_path and current_path):

                choices.append((_("Identify song"), "identify_song"))

            if "://" not in current_path and current_path and not self._playback.isPlayingStream():

                choices.append((_("Submit fingerprint to AcoustID"), "submit_fingerprint"))

            resume_state = self._playback.isPaused() or self._playback.isStopped()

            stop_resume_label = _("Resume") if resume_state else _("Stop")

            choices.append((stop_resume_label, "stop_resume"))

        if self._currentEpisodeDescription():

            choices.append((_("Show description fullscreen"), "description"))

        choices.append((_("Show lyrics fullscreen"), "lyrics"))

        choices.append((_("Show cover art fullscreen"), "cover"))

        choices.append((_("Cancel"), "cancel"))

        self.session.openWithCallback(
            self._unifiedActionMenuChosen,
            ChoiceBox,
            title=_("Player"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _currentEpisodeDescription(self):
        """
        Round 231: the remembered description of the currently loaded
        podcast episode, or None (see PodcastManager.rememberEpisode).
        """

        info = podcast_manager.getEpisodeInfo(self._playback.getCurrentFile())

        return info.get("description") if info else None

    # ------------------------------------------------------------------

    def yellowPressed(self) -> None:
        """
        Round 231, per direct request: YELLOW shows the playing
        podcast episode's description fullscreen (plain text, manual
        scrolling only, no automatic scrolling); for anything else it
        shows the lyrics exactly as before.
        """

        # 1.4.011: YELLOW opens the Information panel fullscreen (any page; for a podcast
        # episode the description page comes first)
        self._showLyricsFullscreen()

    # ------------------------------------------------------------------

    def _showDescriptionFullscreen(self) -> None:

        description = self._currentEpisodeDescription()

        if not description:

            self.session.open(MessageBox, _("No description available."), MessageBox.TYPE_INFO, timeout=3)

            return

        info = podcast_manager.getEpisodeInfo(self._playback.getCurrentFile()) or {}

        title = info.get("title") or _("Description")

        self.session.open(
            LyricsFullscreenScreen,
            title,
            description,
            None,
            True,
        )

    # ------------------------------------------------------------------

    def _updateYellowHint(self) -> None:
        """
        Round 231: YELLOW's hint reads "Description" while a podcast
        episode with a description is loaded, "Lyrics" otherwise.
        """

        # 1.4.011: YELLOW always reads "Info fullscreen" (set when the labels are created)
        return

        has_description = bool(self._currentEpisodeDescription())

        if has_description == getattr(self, "_yellow_hint_is_description", None):
            return

        self._yellow_hint_is_description = has_description

        word = _("Description") if has_description else _("Lyrics")

        try:

            self["key_yellow"].setText(word)

            if self._skin_variant in ("vintage_radio", "test_skin", "jukebox"):

                self["hint_color_yellow"].setText(word)

            else:

                self["hint_color_yellow"].setText(_("YELLOW: Description") if has_description else _("YELLOW: Lyrics"))

        except Exception as error:

            logger.verbose(f"[MainScreen] _updateYellowHint failed: {error}")

    # ------------------------------------------------------------------

    def _showLyricsFullscreen(self) -> None:

        filename = self._playback.getCurrentFile()

        text = None

        if filename:

            lyrics = lyrics_manager.getLyrics(filename)

            if lyrics.get("source") != "none":

                text = lyrics.get("text")

        self.session.open(
            LyricsFullscreenScreen,
            _("Lyrics"),
            text or _("No lyrics available."),
            self._information_panel,
        )

    # ------------------------------------------------------------------

    def _showCoverArtFullscreen(self) -> None:

        if self._cover_art_path:

            self.session.open(CoverArtFullscreenScreen, self._cover_art_path)

        else:

            self.session.open(MessageBox, _("No cover art available."), MessageBox.TYPE_INFO, timeout=3)

    # ------------------------------------------------------------------

    def _unifiedActionMenuChosen(self, choice) -> None:

        if choice is None or choice[1] == "cancel":
            return

        if choice[1] == "back":

            self._reopenSourceScreen()

        elif choice[1] == "clear_radio_history":

            self.session.openWithCallback(
                self._radioHistoryClearConfirmed,
                MessageBox,
                _("Clear Internet Radio listening history?"),
                MessageBox.TYPE_YESNO,
            )

        elif choice[1] == "record_start":

            self._startRadioRecording()

        elif choice[1] == "record_stop":

            recording_manager.stop()

        elif choice[1] == "identify_song":

            self._identifySong()

        elif choice[1] == "submit_fingerprint":

            self._submitFingerprint(False)

        elif choice[1] == "timeshift_live":

            self._playback.timeshiftGoLive()

        elif choice[1] == "add_to_favorites":

            self._addCurrentStationToFavorites()

        elif choice[1] == "remove_from_favorites":

            self._removeCurrentStationFromFavorites()

        elif choice[1] == "stop_resume":

            if self._playback.isPaused():

                self._resume()

            elif self._playback.isStopped():

                self._replayCurrent()

            else:

                self.stopPressed()

        elif choice[1] == "description":

            self._showDescriptionFullscreen()

        elif choice[1] == "lyrics":

            self._showLyricsFullscreen()

        elif choice[1] == "cover":

            self._showCoverArtFullscreen()

    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Radio recording (Round 240, 1.3.002)
    # ------------------------------------------------------------------

    _RECORDING_START_MESSAGES = {
        "no_folder": "No recording folder available. Set one in Settings, or connect a disk/USB.",
        "no_space": "Not enough free disk space for recording.",
        "already": "Recording is already in progress.",
        "no_url": "No stream to record.",
    }

    _RECORDING_END_MESSAGES = {
        "hls": "Recording is not supported for this stream type (HLS).",
        "hls_encrypted": "This HLS stream is encrypted, so it cannot be recorded.",
        "playlist": "This stream address is a playlist, not a direct stream, so it cannot be recorded.",
        "not_audio": "This address did not return an audio stream, so it cannot be recorded.",
        "connection_lost": "Recording stopped: the stream connection was lost.",
        "no_space": "Recording stopped: disk space ran out.",
        "write_failed": "Recording failed: the file could not be written.",
        "empty": "Recording failed: nothing was received.",
    }

    def _startRadioRecording(self) -> None:
        """
        Start recording the radio stream that is playing now (OK menu).
        The stream is copied to a file by RecordingManager's own
        thread; playback is not affected. With timeshift history in
        the buffer the user chooses where the recording begins.
        """

        if not self._playback.isPlayingStream():
            return

        buffered = self._playback.getTimeshiftBufferedSeconds()

        if buffered >= 10:

            self.session.openWithCallback(
                self._recordingStartChosen,
                ChoiceBox,
                title=_("Start recording"),
                list=[
                    (_("From the start of the time shift ({0})").format(self._formatTime(buffered)), "start"),
                    (_("From now"), "now"),
                ],
            )

            return

        self._beginRadioRecording(False)

    _SONG_ID_MESSAGES = {
        "no_key": "Set your AcoustID application key in Settings first (free at acoustid.org/new-application).",
        "no_fpcalc": "No tool for making an audio fingerprint was found on this receiver.",
        "no_tool": "The bundled fingerprint tool does not run on this receiver's processor. See the log for details.",
        "no_decoder": "No audio decoder (ffmpeg or gst-launch-1.0) was found on this receiver for song identification.",
        "no_sample": "Could not get an audio sample to identify (HLS streams need Radio time shift to be on).",
        "not_found": "The song was not recognized.",
        "network": "Song identification failed: the AcoustID service could not be reached.",
        "busy": "Song identification is already running.",
        "failed": "Song identification failed.",
    }

    def _identifySong(self) -> None:
        """
        Round 255: identify the playing song from an audio sample via
        AcoustID (song_identifier.py). Radio: the last ~25 s of the time
        shift buffer (or a fresh capture of the stream); files: the file.
        """

        path = self._playback.getCurrentFile() or ""

        api_key = str(config_manager.get("recognition.acoustid_key", "") or "").strip()

        fpcalc_path = str(config_manager.get("recognition.fpcalc_path", "") or "").strip()

        if self._playback.isPlayingStream():

            if self._playback.isTimeshiftActive():

                playback = self._playback

                status = song_identifier.start(
                    api_key,
                    fpcalc_path,
                    sample_provider=lambda target, stop: playback.exportTimeshiftSong(target, stop),
                )

            else:

                status = song_identifier.start(api_key, fpcalc_path, stream_url=path)

        elif path and "://" not in path:

            duration = self._playback.getDuration()

            status = song_identifier.start(
                api_key, fpcalc_path, file_path=path, track_duration=int(duration or 0)
            )

        else:

            status = "no_sample"

        if status != "ok":

            self.session.open(
                MessageBox,
                _(self._SONG_ID_MESSAGES.get(status, "Song identification failed.")),
                MessageBox.TYPE_INFO,
                timeout=8,
            )

            return

        self.session.open(MessageBox, _("Identifying the song..."), MessageBox.TYPE_INFO, timeout=3)

    _SONG_SUBMIT_MESSAGES = {
        "no_key": "Set your AcoustID application key in Settings first.",
        "no_user_key": "Set your AcoustID user key in Settings first (get it at https://acoustid.org/api-key after signing in).",
        "no_tags": "The file has no usable tags. Submitting needs a MusicBrainz ID or both artist and title in the tags.",
        "no_duration": "The length of the track is not known, so it cannot be submitted.",
        "no_fpcalc": "No tool for making an audio fingerprint was found on this receiver.",
        "no_tool": "The bundled fingerprint tool does not run on this receiver's processor. See the log for details.",
        "no_decoder": "No audio decoder (ffmpeg or gst-launch-1.0) was found on this receiver.",
        "no_sample": "Could not read audio from the file.",
        "network": "Submitting failed: the AcoustID service could not be reached.",
        "busy": "A submission is already running.",
        "failed": "Submitting failed.",
    }

    def _submitFingerprint(self, force: bool) -> None:
        """1.5.000: fingerprint the playing local file and submit it to AcoustID."""

        path = (getattr(self, "_submit_path", "") if force else "") or self._playback.getCurrentFile() or ""

        api_key = str(config_manager.get("recognition.acoustid_key", "") or "").strip()

        user_key = str(config_manager.get("recognition.acoustid_user_key", "") or "").strip()

        fpcalc_path = str(config_manager.get("recognition.fpcalc_path", "") or "").strip()

        duration = int(self._playback.getDuration() or 0) if path == (self._playback.getCurrentFile() or "") else 0

        self._submit_path = path

        status = song_submitter.start(api_key, user_key, path, duration, fpcalc_path, force)

        if status != "ok":

            self.session.open(
                MessageBox,
                _(self._SONG_SUBMIT_MESSAGES.get(status, "Submitting failed.")),
                MessageBox.TYPE_INFO,
                timeout=8,
            )

            return

        self.session.open(MessageBox, _("Making the fingerprint and submitting it. This takes about half a minute..."), MessageBox.TYPE_INFO, timeout=4)

    def _submitAnywayChosen(self, answer) -> None:

        if answer:
            self._submitFingerprint(True)

    def _pollSongSubmission(self) -> None:

        result = song_submitter.popResult()

        if result is None:
            return

        status = result.get("status")

        label = result.get("label") or ""

        if status == "submitted":

            state = result.get("state")

            self._log(f"Fingerprint submitted: {label} ({state})")

            text = (
                _("Submitted: {0}\nThe fingerprint is now in the AcoustID database.")
                if state == "imported"
                else _("Submitted: {0}\nAcoustID is still processing it; it should appear in the database shortly.")
            ).format(label)

            if result.get("mbid"):
                text += "\n" + _("MusicBrainz ID: sent with the tags.")
            else:
                text += "\n" + _("MusicBrainz ID: not in the tags, so AcoustID can only match by artist and title. Tag the file with MusicBrainz Picard to link it for sure.")

            if result.get("unlinked"):
                text += "\n" + _("This sound was already known to AcoustID but was not linked to a MusicBrainz recording.")

            self.session.open(MessageBox, text, MessageBox.TYPE_INFO, timeout=20)

            return

        if status == "exists":

            match = result.get("match") or {}

            self._log(f"Fingerprint already in AcoustID: {match.get('artist')} - {match.get('title')}")

            self.session.openWithCallback(
                self._submitAnywayChosen,
                MessageBox,
                _("This track is already in the AcoustID database as:\n{0} - {1}\n\nSubmit it anyway?").format(
                    match.get("artist") or _("Unknown"), match.get("title") or ""
                ),
                MessageBox.TYPE_YESNO,
                default=False,
            )

            return

        message = _(self._SONG_SUBMIT_MESSAGES.get(status, "Submitting failed."))

        if status in ("failed", "network") and result.get("detail"):
            message += "\n" + str(result["detail"])

        self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=10)

    def _pollSongIdentification(self) -> None:

        self._pollSongSubmission()

        result = song_identifier.popResult()

        if result is None:
            return

        if result.get("status") == "ok":

            match = result["match"]

            lines = [f"{match.get('artist') or _('Unknown')} - {match.get('title')}"]

            if match.get("album"):
                lines.append(f"{_('Album')}: {match['album']}")

            lines.append(f"{_('Match')}: {int(round(match.get('score', 0) * 100))}%")

            self._log("Song identified: " + " | ".join(lines))

            self.session.open(MessageBox, "\n".join(lines), MessageBox.TYPE_INFO, timeout=20)

            return

        self.session.open(
            MessageBox,
            _(self._SONG_ID_MESSAGES.get(result.get("status"), "Song identification failed.")),
            MessageBox.TYPE_INFO,
            timeout=8,
        )

    def _recordingStartChosen(self, choice) -> None:

        if choice is None:
            return

        self._beginRadioRecording(choice[1] == "start")

    def _beginRadioRecording(self, from_start: bool) -> None:

        if not self._playback.isPlayingStream():
            return

        url = self._playback.getCurrentFile()

        station = self._last_radio_station or {}

        name = station.get("name") or ""

        relay_url = self._playback.getTimeshiftRecordingUrl(from_start)

        if relay_url:
            ok, result = recording_manager.startRadioRecording(name, relay_url, source_url=url)
        else:
            ok, result = recording_manager.startRadioRecording(name, url)

        if ok:

            self._log(f"Radio recording started: {name} -> {result}")

            self.session.open(
                MessageBox,
                _("Recording started: {0}").format(name or _("Radio")),
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            self._log(f"Radio recording not started: {result}")

            self.session.open(
                MessageBox,
                _(self._RECORDING_START_MESSAGES.get(result, "Recording could not be started.")),
                MessageBox.TYPE_ERROR,
                timeout=6,
            )

    # ------------------------------------------------------------------

    def _pollRecording(self) -> None:
        """
        Called once a second: ends a recording when the stream it
        records is no longer the one being played (station changed,
        stopped, other source), and reports a finished recording.
        """

        self._pollSongIdentification()

        reason = self._playback.popTimeshiftFailure()

        if reason in ("no_space", "connection_lost"):

            self.session.open(
                MessageBox,
                (
                    _("Time shift stopped: disk space ran out. Playing the stream directly.")
                    if reason == "no_space"
                    else _("Time shift stopped: the connection was lost. Playing the stream directly.")
                ),
                MessageBox.TYPE_INFO,
                timeout=6,
            )

        status = recording_manager.getStatus()

        if status["active"]:

            same_stream = (
                self._playback.isPlayingStream()
                and not self._playback.isStopped()
                and self._playback.getCurrentFile() == status.get("url")
            )

            if not same_stream:

                self._log("Recording stopped: the recorded stream is no longer playing.")

                recording_manager.stop()

        event = recording_manager.popFinishedEvent()

        while event is not None:

            self._reportRecordingEvent(event)

            event = recording_manager.popFinishedEvent()

    # ------------------------------------------------------------------

    _DOWNLOAD_END_MESSAGES = {
        "connection_lost": "Download failed: the connection was lost.",
        "no_space": "Download stopped: disk space ran out.",
        "not_audio": "This address did not return an audio stream, so it cannot be recorded.",
    }

    def _reportRecordingEvent(self, event) -> None:
        """Tells the user how a finished radio recording / podcast download ended."""

        is_podcast = event.get("kind") == "podcast"

        name = event.get("title") if is_podcast else event.get("name")

        name = name or _("Radio")

        message = event.get("message") or ""

        if event.get("status") == "done":

            if is_podcast:

                text = _("Episode saved: {0}").format(os.path.basename(event.get("path", "")))

            else:

                text = _("Recording saved: {0}").format(os.path.basename(event.get("path", "")))

            if message:

                text += "\n" + _(self._RECORDING_END_MESSAGES.get(message, "Recording stopped early."))

            if event.get("playlist"):

                text += "\n" + _("Added to playlist: {0}").format(event["playlist"])

            self.session.open(MessageBox, text, MessageBox.TYPE_INFO, timeout=6)

        else:

            if is_podcast:

                reason = _(self._DOWNLOAD_END_MESSAGES.get(message, "Download failed."))

            else:

                reason = _(self._RECORDING_END_MESSAGES.get(message, "Recording failed."))

            self.session.open(MessageBox, f"{name}: {reason}", MessageBox.TYPE_ERROR, timeout=8)

    # ------------------------------------------------------------------

    def _radioHistoryClearConfirmed(self, confirmed) -> None:
        """
        Device test round 9 -- same confirmation text and action as
        SettingsScreen's own clearRadioHistoryPressed()/
        _radioHistoryClearConfirmed(), just reachable from MainScreen's
        Player OK-menu directly while radio is playing, without a
        detour through Settings.
        """

        if not confirmed:
            return

        internetradio_manager.clearHistory()

        self._log("Radio history cleared (from Player menu).")

    # ------------------------------------------------------------------

    def _addCurrentStationToFavorites(self) -> None:
        """
        Device test round 9 asked for "lisää soittolistaan" while radio
        is playing; device test round 11 corrected the target: radio
        stations belong in internetradio_manager's own favorite lists
        (General + any others), never in a local file playlist -- "ei
        tiedostot-soittolistaa, joka jää vain tiedostoselaimen
        käyttöön" (not the Files playlist, which stays File-Browser-
        only). Renamed from the original "Add to playlist"/"Remove
        from playlist" to "Add to Favorites"/"Remove from Favorites"
        to match, since this is exactly RadioBrowserScreen's own
        existing terminology and mechanism
        (_chooseFavoriteList()/addFavorite()) for the same action --
        just reachable directly from the Player menu now too, without
        a detour through RadioBrowserScreen.
        """

        station = self._last_radio_station

        if not station:
            return

        names = internetradio_manager.getFavoriteListNames()

        choices = [(name, name) for name in names]

        choices.append((_("Create New"), "__new__"))
        choices.append((_("Cancel"), "__cancel__"))

        self.session.openWithCallback(
            lambda choice: self._addStationToFavoritesChosen(choice, station),
            ChoiceBox,
            title=_("Select favorite list"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _addStationToFavoritesChosen(self, choice, station) -> None:

        if choice is None or choice[1] == "__cancel__":
            return

        if choice[1] == "__new__":

            self.session.openWithCallback(
                lambda text: self._addStationToNewFavoriteList(text, station),
                VirtualKeyBoard,
                title=_("New favorite list name"),
                text="",
            )

            return

        self._finishAddStationToFavorites(choice[1], station)

    # ------------------------------------------------------------------

    def _addStationToNewFavoriteList(self, list_name, station) -> None:

        if not list_name:
            return

        internetradio_manager.createFavoriteList(list_name)

        self._finishAddStationToFavorites(list_name, station)

    # ------------------------------------------------------------------

    def _finishAddStationToFavorites(self, list_name: str, station) -> None:

        if internetradio_manager.addFavorite(station, list_name=list_name):

            self.session.open(
                MessageBox,
                _("Added to favorites: %s") % list_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            self.session.open(MessageBox, _("Unable to add to favorites."), MessageBox.TYPE_ERROR)

    # ------------------------------------------------------------------

    def _removeCurrentStationFromFavorites(self) -> None:
        """
        See _addCurrentStationToFavorites()'s own docstring for why
        this targets internetradio_manager's favorites, not
        playlist_manager. Only existing favorite lists are offered
        (nothing sensible to create here).
        """

        station = self._last_radio_station

        if not station or not station.get("stationuuid"):
            return

        names = internetradio_manager.getFavoriteListNames()

        if not names:

            self.session.open(MessageBox, _("No favorite lists available."), MessageBox.TYPE_INFO, timeout=3)

            return

        choices = [(name, name) for name in names]

        choices.append((_("Cancel"), "__cancel__"))

        self.session.openWithCallback(
            lambda choice: self._removeStationFromFavoritesChosen(choice, station["stationuuid"]),
            ChoiceBox,
            title=_("Select favorite list"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _removeStationFromFavoritesChosen(self, choice, stationuuid: str) -> None:

        if choice is None or choice[1] == "__cancel__":
            return

        list_name = choice[1]

        if internetradio_manager.removeFavorite(stationuuid, list_name=list_name):

            self.session.open(
                MessageBox,
                _("Removed from favorites: %s") % list_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            self.session.open(
                MessageBox,
                _("Station not found in favorites: %s") % list_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

    # ------------------------------------------------------------------

    def _reopenSourceScreen(self) -> None:
        """
        Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu": "Selecting
        Back returns the user to the view from which MainScreen was
        opened." self._last_source_screen is set on a successful
        ("played") close of the relevant screen -- see
        _mediaScreenClosed()/_browserClosed() -- or directly by
        playRadioStation() for radio playback that never opened a
        screen at all. No known origin (nothing has played yet this
        session) used to fall back to the now-removed Main Menu.

        Round 190, per direct request (Main Menu removed entirely --
        see menuPressed()'s own round 190 comment): the "no known
        origin" fallback now opens the same startup source-chooser
        _openStartupChooser() already shows for OK on an empty
        MainScreen (Internet Radio/Local Music/Music Library/
        Playlists/Podcasts/Cancel) instead -- a closer match for "no
        known source, what do you want to do" than Settings would be,
        and reuses an existing, already-correct mechanism rather than
        introducing a new one.
        """

        reopeners = {
            "radio": self.openRadioBrowserScreen,
            "browser": self.openBrowser,
            "playlist": self.openPlaylistScreen,
            "podcast": self.openPodcastScreen,
            "music_library": self.openMusicLibraryScreen,
        }

        reopener = reopeners.get(self._last_source_screen)

        if reopener is not None:

            reopener()

        else:

            self._openStartupChooser()

    # ------------------------------------------------------------------

    def _openStartupChooser(self) -> None:
        """
        Build 0007, device test round 8 -- OK on an empty MainScreen
        (nothing playing yet) asks which source to open, instead of
        always going straight to BrowserScreen: "Kun ohjelma
        käynnistyy, niin jos painaa ok, voisi tulla kysely
        avataaanko internetradio, paikallinen musiikki vai
        soittolistat."
        """

        choices = [
            (_("Internet Radio"), "radio"),
            (_("Local Music"), "local"),
            (_("Music Library"), "music_library"),
            (_("Playlists"), "playlists"),
            (_("Podcasts"), "podcast"),
            (_("Cancel"), "cancel"),
        ]

        self.session.openWithCallback(
            self._startupChoiceMade,
            ChoiceBox,
            title=_("What would you like to open?"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _startupChoiceMade(self, choice) -> None:

        if choice is None or choice[1] == "cancel":
            return

        action = choice[1]

        if action == "radio":

            # Round 253: a station is already playing -- open the
            # station browser instead of restarting the last station.
            if self._playback.isPlayingStream() and not self._playback.isStopped():

                self.openRadioBrowserScreen()

            else:

                self._startRadioMode()

        elif action == "local":

            self.openBrowser()

        elif action == "music_library":

            self.openMusicLibraryScreen()

        elif action == "playlists":

            self.openPlaylistScreen()

        elif action == "podcast":

            self.openPodcastScreen()

    # ------------------------------------------------------------------

    def _startRadioMode(self) -> None:
        """
        "Jos valitsee radio, niin mainscreen voisi mennä suosikkitilaan
        ja alkaa soittamaan historian viimeisintä kanavaa. Jos
        historiassa ei ole kanavaa, niin sitten general-listalta ja jos
        ei sielläkään ole kanavaa, niin sitten avaa internetradion
        kanavien haun."

        Tries, in order: the most recent history entry, the first
        station in the "General" favorite list, and finally
        RadioBrowserScreen itself (to search) if neither has anything.

        Round 208, per direct request ("soita edellinen radiokanava
        automaattisesti (Oletuksena: Kyllä). Näin voi vaikuttaa että
        kun valitsee internetradion, niin lähteekö soittamaan
        edellistä kanavaa vai meneekä kanavien hakulistaan" -- let the
        user turn this whole history/favourite auto-resume behaviour
        off): when radio.auto_resume_on_select is off, this always
        goes straight to RadioBrowserScreen's own channel search/
        browse list instead, regardless of whether a history or
        favourite station exists -- distinct from radio.resume_on_start
        (plugin.py), which only ever fires once, automatically, at
        MediaPlayer3's own launch; this governs every later explicit
        "Internet Radio" selection during the same session.
        """

        if not config_manager.get("radio.auto_resume_on_select", True):

            self.openRadioBrowserScreen()

            return

        history = internetradio_manager.getHistory()

        if history:

            self._radio_list_name = "history"

            self._radio_list = history

            self._radio_index = 0

            self._playRadioListEntry(history[0])

            return

        general = internetradio_manager.getFavorites("General")

        if general:

            self.playRadioStation(general[0], list_name="General")

            return

        self.openRadioBrowserScreen()

    # ------------------------------------------------------------------

    def playPressed(self) -> None:

        logger.verbose("[MainScreen] PLAY pressed.")

        if self._playback.isPaused():

            self._resume()

            return

        if self._playback.hasMedia() and self._playback.isStopped():

            self._replayCurrent()

            return

        if not self._playback.hasMedia():

            self.openBrowser()

    # ------------------------------------------------------------------

    def pausePressed(self) -> None:
        """
        Build 0009, device test round 12: a real device log showed
        KEY_OK pressed while a station was confirmed actively playing
        (Now Playing correctly showing the current song), followed
        immediately by the underlying stream stopping -- togglePause()
        has no stream-specific handling, and a live stream apparently
        can't be cleanly paused/resumed the way a local file can
        through this backend (GStreamer or ExtEplayer3): the pause
        attempt stops it outright, MediaPlayer3's own state then
        incorrectly shows "paused", and a later resume attempt hits a
        service that's already dead -- nothing comes back, with no
        clear way out. While streaming, this now stops the stream
        cleanly instead (the same confirmed-working path the
        dedicated STOP key already uses) rather than attempting a
        pause that doesn't actually work -- okPressed()'s own
        isStopped() branch then restarts the same station fresh on
        the next OK press (see _replayCurrent()).
        """

        logger.verbose("[MainScreen] PAUSE pressed.")

        if self._playback.isPlayingStream() and not self._playback.isTimeshiftActive():

            self.stopPressed()

            return

        if self._playback.togglePause():

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Pause failed"))

    # ------------------------------------------------------------------

    def stopPressed(self) -> None:

        logger.verbose("[MainScreen] STOP pressed.")

        self._log("Playback stopped.")

        if self._playback.stop():

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Stop failed"))

    # ------------------------------------------------------------------

    def nextTrackPressed(self) -> None:

        logger.verbose("[MainScreen] NEXT pressed.")

        if self._playback.nextTrack():

            self._updateDisplay()

        else:

            self._statusbar.showError(_("No next track"))

    # ------------------------------------------------------------------

    def previousTrackPressed(self) -> None:

        logger.verbose("[MainScreen] PREVIOUS pressed.")

        if self._playback.previousTrack():

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Already at first track"))

    # ------------------------------------------------------------------

    def seekForwardPressed(self) -> None:
        """
        Build 0009, device test round 2: a device log showed this
        firing regardless of the active panel -- only
        seekForwardShortPressed()/seekBackwardShortPressed() (LEFT/
        RIGHT) had been made panel-aware, the dedicated FF/RW keys
        were missed entirely. Confirmed from a real log: switching to
        the Playlist Panel and pressing RIGHT correctly switched
        playlists, but a follow-up press of the dedicated seek-forward
        key still seeked 30s regardless. MAINSCREEN_SPEC.md only lists
        seeking under the Player Panel, so this now matches
        seekForwardShortPressed()'s own guard.
        """

        logger.verbose("[MainScreen] SEEK FORWARD pressed.")

        if self._active_panel != "player":
            return

        self._seek(self._getSeekStep())

    # ------------------------------------------------------------------

    def seekBackwardPressed(self) -> None:
        """
        Build 0009, device test round 2 -- see seekForwardPressed()'s
        docstring; same fix, opposite direction.
        """

        logger.verbose("[MainScreen] SEEK BACKWARD pressed.")

        if self._active_panel != "player":
            return

        self._seek(-self._getSeekStep())

    # ------------------------------------------------------------------

    def _getSeekStep(self) -> int:
        """
        Return the configured long seek step in seconds
        (playback.seek_step_seconds, Build 0006 device test round 3),
        falling back to SEEK_STEP_LONG if the config value is missing
        or invalid.
        """

        try:
            return int(config_manager.get("playback.seek_step_seconds", self.SEEK_STEP_LONG))

        except (TypeError, ValueError):
            return self.SEEK_STEP_LONG

    # ------------------------------------------------------------------

    def seekForwardShortPressed(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md -- dispatches by active panel:
        Playlist Panel switches the active playlist/radio list,
        Information Panel switches to the next information page,
        Player Panel seeks forward (Build 0007/0008 behaviour,
        unchanged) for local files.

        Build 0009, device test round 9: while streaming Internet
        Radio, Player Panel now switches the active favorite list
        instead of attempting a seek -- seeking a live stream was
        always a no-op anyway (PlaybackController rejects it, no
        seekable timeline), so per user request ("Koska radiokanavia
        ei voi kelata... Laitetaan Player tilassa sivunuolilla
        suosikkilistan vaihto") this repurposes the key productively
        for radio specifically, without changing anything for local
        file playback.
        """

        logger.verbose("[MainScreen] RIGHT pressed.")

        if self._active_panel == "playlist":

            self._switchActivePlaylist(1)

            return

        if self._active_panel == "information":

            self._information_panel.switchPage(1)

            self._updateDisplay()

            return

        if self._playback.isPlayingStream():

            self._switchActivePlaylist(1)

            return

        self._seek(self.SEEK_STEP_SHORT)

    # ------------------------------------------------------------------

    def seekBackwardShortPressed(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md -- see
        seekForwardShortPressed()'s docstring; same dispatch, opposite
        direction.
        """

        logger.verbose("[MainScreen] LEFT pressed.")

        if self._active_panel == "playlist":

            self._switchActivePlaylist(-1)

            return

        if self._active_panel == "information":

            self._information_panel.switchPage(-1)

            self._updateDisplay()

            return

        if self._playback.isPlayingStream():

            self._switchActivePlaylist(-1)

            return

        self._seek(-self.SEEK_STEP_SHORT)

    # ------------------------------------------------------------------

    def upPressed(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md -- dispatches by active panel:
        Playlist Panel moves the selection, Information Panel scrolls
        the current page, Player Panel steps to the previous track (or
        radio station, while streaming -- Build 0007's own
        interpretation of "track" for radio, kept since the new spec
        doesn't say otherwise).
        """

        logger.verbose("[MainScreen] UP pressed.")

        if self._active_panel == "playlist":

            self["playlist_list"].up()

            return

        if self._active_panel == "information":

            self._information_panel.scroll(-1)

            self._updateDisplay()

            return

        if self._playback.isPlayingStream():

            self._radioStationStep(-1)

        else:

            self.previousTrackPressed()

    # ------------------------------------------------------------------

    def downPressed(self) -> None:
        """
        Build 0009, MAINSCREEN_SPEC.md -- see upPressed()'s docstring;
        same dispatch, opposite direction.
        """

        logger.verbose("[MainScreen] DOWN pressed.")

        if self._active_panel == "playlist":

            self["playlist_list"].down()

            return

        if self._active_panel == "information":

            self._information_panel.scroll(1)

            self._updateDisplay()

            return

        if self._playback.isPlayingStream():

            self._radioStationStep(1)

        else:

            self.nextTrackPressed()

    # ------------------------------------------------------------------

    def _seek(self, offset_seconds: int) -> None:
        """
        Build 0008, device test round 6: a device log showed the
        dedicated seek keys reaching here while an Internet Radio
        stream was playing, which PlaybackController now rejects
        (streams have no seekable timeline) -- silently ignored here
        too, rather than showing "Seek failed", since this isn't a
        failure from the user's point of view, just a key that
        doesn't apply while streaming (LEFT/RIGHT already treats
        streaming differently for the same reason).
        """

        if not self._playback.hasMedia():
            return

        if self._playback.isPlayingStream() and not self._playback.isTimeshiftActive():
            return

        success = (
            self._playback.seekForward(offset_seconds)
            if offset_seconds >= 0
            else self._playback.seekBackward(-offset_seconds)
        )

        if success:

            # Build 0008, device test round 9: this used to also call
            # self._playback.tick() here, which re-queries GStreamer
            # immediately after the seek -- a device log showed this
            # catching GStreamer still mid-flush from the seek just
            # requested, transiently reporting position 0. The
            # existing sanity check only rejects readings that are
            # implausibly HIGH (the original bug pattern from rounds
            # 1-6), so a too-LOW reading like this got accepted and
            # silently overwrote the correct position
            # seekForward()/seekBackward() had just set via
            # _rebaselineAfterSeek() -- visible as the NEXT seek then
            # computing its target from "current: 0s" instead of the
            # real position. Removing the extra tick() call fixes this
            # at the source: PlaybackController already knows the
            # correct position after a successful seek without
            # needing to ask GStreamer again immediately.
            self._updateDisplay()

        else:

            self._statusbar.showError(_("Seek failed"))

    # ------------------------------------------------------------------

    def pvrPressed(self) -> None:
        """
        Build 0010, BUILD_0010_PLAN.md "PVR Button": "The PVR button
        shall open the same source-selection query that is used when
        entering playback through OK. PVR shall no longer directly
        open BrowserScreen."
        """

        logger.verbose("[MainScreen] PVR pressed.")

        self._openStartupChooser()

    # ------------------------------------------------------------------

    def menuPressed(self) -> None:
        """
        Round 190, per direct request ("Nyt kun musiikkilähteen voi
        valita usealla tavalla, niin mainmenu jää tarpeettomaksi ...
        korvataan menu-nappi viemään suoraan asetukset-sivulle" --
        now that the music source can be picked several other ways,
        the Main Menu router screen is unnecessary; MENU should go
        straight to Settings instead): opens SettingsScreen directly,
        the same as every other screen in the plugin now does (see
        each screen's own round 190 comment). MainMenu (mainmenu.py)
        itself, and every openWithCallback(..., MainMenu) call site,
        is removed entirely across the whole plugin this round -- see
        docs/Claude_notes_build0010.txt's own round 190 entry for the
        full list of call sites this touched.
        """

        logger.verbose("[MainScreen] MENU pressed.")

        self.openSettings()

    # ------------------------------------------------------------------

    def _isDebounced(self, action_name: str, min_interval: float = 0.4) -> bool:
        """
        Returns True if `action_name` fired again too soon after its
        own previous call to be a genuinely new, separate press --
        guards toggle-style handlers against a keymap binding an
        action to both the Make (press) and Break (release) hardware
        events for the same key, which would otherwise fire twice per
        physical press (see this file's Build 0008, device test
        round 8 change history for the confirming device log). 0.4s
        is comfortably longer than the ~0.2-0.3s Make-to-Break gap a
        real device log showed, but far shorter than any two
        deliberate, separate presses a person would make.
        """

        now = time.time()

        last = self._last_action_time.get(action_name, 0.0)

        self._last_action_time[action_name] = now

        return (now - last) < min_interval

    # ------------------------------------------------------------------

    # ------------------------------------------------------------------

    def greenPressed(self) -> None:
        """
        Round 133, per direct request ("Mainscreen... vihreä lisää
        soittolistaan"): adds the currently loaded track
        (self._playback.getCurrentFile()) to the current/target
        playlist, prompting for one first if none is set yet.

        Round 189, per direct request ("vihreälle toiminnoksi
        avaa/lisää, eli jos ei ole soitettavaa, niin se avaa saman
        valikon kuin ok-nappi ja jos on soitto menossa, niin lisää
        soittolistaan, kuten nyt" -- GREEN becomes a dual-purpose
        open/add button: with nothing loaded it opens the exact same
        menu OK would, and with something loaded it keeps adding to
        the playlist exactly as before): round 133's own "nothing
        loaded -> do nothing" branch now delegates to okPressed()
        instead, reusing its existing per-panel dispatch (startup
        chooser / unified action menu / play-selected-entry) rather
        than duplicating any of that logic here.

        Round 201, per direct request ("vihreälle lähde, joka aina
        saman valikon kuin pvr-nappi" -- GREEN becomes a plain,
        single-purpose "Source" button): the add-to-playlist half of
        round 189's own dual purpose moves to RED instead, which now
        handles both directions (add AND remove, via a first choice)
        -- see redPressed()'s own round 201 comment. GREEN no longer
        needs to check whether anything is currently loaded at all:
        it always opens the exact same source-selection query PVR
        does (_openStartupChooser(), see pvrPressed()), regardless of
        whatever is already playing.
        """

        self._openStartupChooser()

    # ------------------------------------------------------------------

    def _afterPlaylistAdd(self, playlist_name: str, filepath: str) -> None:

        added = playlist_manager.addTrack(playlist_name, filepath)

        if added:

            self.session.open(
                MessageBox,
                _("Added to playlist: %s") % playlist_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            box_type = MessageBox.TYPE_ERROR if playlist_manager.getLastSaveError() else MessageBox.TYPE_INFO

            message = (
                _("Save failed: %s") % playlist_manager.getLastSaveError()
                if playlist_manager.getLastSaveError()
                else _("Could not add to playlist.")
            )

            self.session.open(MessageBox, message, box_type, timeout=3)

    # ------------------------------------------------------------------

    def redPressed(self) -> None:
        """
        Round 133, per direct request ("Mainscreen... punainen poista
        soittolistasta"): removes the currently loaded track from the
        current/target playlist -- the inverse of greenPressed() above,
        targeting the exact same playlist concept.

        Round 201, per direct request ("Laitetaan punaiselle
        lisää/poista soittolistalta kahdella kyselyllä (Lisätään/
        poistetaan -> Valitse soittolista)"): RED now offers BOTH
        directions, via a first Add/Remove choice, then the existing
        playlist picker -- GREEN, which used to add here (round 189),
        is now a dedicated "Source" button matching PVR instead (see
        greenPressed()'s own round 201 comment). Still does nothing at
        all if nothing is currently loaded, same as before -- there's
        no file to add OR remove either way.
        """

        filepath = self._playback.getCurrentFile()

        # Round 228, per direct request ("lisää/poista soittolistalta
        # kyselyyn kohta muokkaa soittolistaa. Kun valitsee muokkaa,
        # niin voisi aueta playlistscreen"): a third "Edit playlist"
        # choice opens PlaylistScreen. Unlike Add/Remove it needs no
        # loaded file, so with nothing loaded the query now still
        # opens, offering only Edit playlist (previously RED did
        # nothing at all in that case).
        choices = []

        if filepath:

            choices.append((_("Add to playlist"), "add"))
            choices.append((_("Remove from playlist"), "remove"))

        choices.append((_("Edit playlist"), "edit"))
        choices.append((_("Cancel"), "cancel"))

        self.session.openWithCallback(
            self._playlistAddRemoveChoiceMade,
            ChoiceBox,
            title=_("Playlist"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _playlistAddRemoveChoiceMade(self, choice) -> None:

        if choice is None or choice[1] == "cancel":

            return

        if choice[1] == "edit":

            self.openPlaylistScreen()

            return

        filepath = self._playback.getCurrentFile()

        if not filepath:

            return

        if choice[1] == "add":

            self._requireCurrentPlaylist(lambda name: self._afterPlaylistAdd(name, filepath))

        else:

            self._requireCurrentPlaylist(lambda name: self._afterPlaylistRemove(name, filepath))

    # ------------------------------------------------------------------

    def _afterPlaylistRemove(self, playlist_name: str, filepath: str) -> None:

        removed = playlist_manager.removeTrackByPath(playlist_name, filepath)

        message = _("Removed from playlist: %s") % playlist_name if removed else _("Not found in playlist: %s") % playlist_name

        self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=3)

    # ------------------------------------------------------------------

    def _requireCurrentPlaylist(self, callback) -> None:
        """
        Round 133: MainScreen's own simplified equivalent of
        BrowserScreen's own _requireCurrentPlaylist() -- calls back
        immediately with the already-set target playlist, or opens a
        picker first if none is set yet. Unlike BrowserScreen's own
        version, there's no force_prompt parameter: MainScreen has no
        UI path yet for explicitly changing an already-set target
        (BrowserScreen's own GREEN, in its own Playlist column, is
        that path there) -- a reasonable follow-up if this turns out
        to be needed, not attempted here.

        Round 134, per direct request ("jos on soittamassa radiota,
        niin ehdottaisi vihreää painettaessa soittolistaksi
        general(radio) ja tiedostoilla Tiedostot"): MainScreen plays
        both local files and Internet Radio through the SAME
        _current_playlist_name, which round 133's own picker never
        distinguished -- a radio stream and a local file don't belong
        in the same playlist by default. The picker's own top entry is
        now a smart suggestion depending on self._playback.
        isPlayingStream(): "General (radio)" while playing a stream,
        or _defaultPlayPlaylistName()'s own existing "Files" string
        while playing a local file -- reusing that exact string rather
        than inventing a second one, for the same local-file case
        BrowserScreen's own quick-play already uses it for. The
        suggestion is de-duplicated out of the regular playlist list
        below it if a playlist by that exact name already exists, so
        it's never shown twice.
        """

        if self._current_playlist_name:

            callback(self._current_playlist_name)

            return

        suggested_name = _("General (radio)") if self._playback.isPlayingStream() else _defaultPlayPlaylistName()

        names = playlist_manager.getPlaylistNames()

        choices = [(_("Suggested: %s") % suggested_name, suggested_name)]

        choices.extend((name, name) for name in names if name != suggested_name)

        choices.append((_("Create new playlist..."), "__new__"))
        choices.append((_("Cancel"), "__cancel__"))

        self.session.openWithCallback(
            lambda choice: self._playlistPickerChosen(choice, callback),
            ChoiceBox,
            title=_("Select playlist"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _playlistPickerChosen(self, choice, callback) -> None:

        if choice is None or choice[1] == "__cancel__":

            return

        if choice[1] == "__new__":

            self.session.openWithCallback(
                lambda text: self._newPlaylistNameEntered(text, callback),
                VirtualKeyBoard,
                title=_("New playlist name"),
                text="",
            )

            return

        self._current_playlist_name = choice[1]

        callback(choice[1])

    # ------------------------------------------------------------------

    def _newPlaylistNameEntered(self, text, callback) -> None:

        if not text:

            return

        playlist_manager.createPlaylist(text)

        self._current_playlist_name = text

        callback(text)

    # ------------------------------------------------------------------

    def infoPressed(self) -> None:
        """
        Round 139 -- renamed from helpPressed() (see guide_manager.py's
        own round 139 comment for the full rename reasoning). Opens a
        single combined guide document (round 145: previously
        switched between player.md/playlist.md/information.md
        depending on self._active_panel -- but the Player/Information
        cycle round 132 established, and confirmed still true now, is
        the only cycle EPG/INFO's own sibling key (BLUE) ever visits;
        "playlist" was already unreachable there, so a separate guide
        page for it was never actually openable either. One page
        covering both panels needs no active_panel check at all).
        """

        logger.verbose("[MainScreen] INFO pressed.")

        title, content = guide_manager.getGuide("mainscreen")

        self.session.open(GuideScreen, title, content)

    # ------------------------------------------------------------------

    def radioPressed(self) -> None:
        """
        Build 0007, device test round 3 -- refined from round 2's
        local/radio toggle: "Kun radiotilassa painaa radio-nappia,
        niin voisi aueta browser." (While in radio mode, pressing
        RADIO could open Browser.)

        Not playing a stream: switches TO radio -- resumes the last-
        played station if there is one, otherwise opens
        RadioBrowserScreen to pick one.

        Already playing a stream: opens BrowserScreen, instead of
        silently resuming the last local file as round 2 did --
        RADIO now reads as a forward-cycling shortcut (local/nothing
        -> radio -> browse local -> ...) rather than a strict toggle.
        """

        logger.verbose("[MainScreen] RADIO pressed.")

        if self._playback.isPlayingStream():

            self.openBrowser()

            return

        if self._last_radio_station:

            self.playRadioStation(self._last_radio_station, list_name=self._radio_list_name)

        else:

            self.openRadioBrowserScreen()

    # ------------------------------------------------------------------

    def exitPressed(self) -> None:

        logger.verbose("[MainScreen] EXIT pressed.")

        if self._playback.isPlaying() or self._playback.isPaused():

            self._log("EXIT: stopping playback (press again to close).")

            self.stopPressed()

            return

        self.closePlayer()

# End of Part 2
    # ------------------------------------------------------------------
    # Internet Radio (Build 0007 -- BUILD_0007_PLAN.md "MainScreen
    # Navigation")
    # ------------------------------------------------------------------

    def playRadioStation(self, station, list_name=None) -> bool:
        """
        Prepare and play `station` (a RadioBrowser station dict),
        opened from RadioBrowserScreen or Main Menu's Internet Radio
        entry. Refreshes the active navigation list (favorites or
        history, per Settings) and positions _radio_index on the
        station just played, so UP/DOWN work immediately afterwards.
        """

        result = internetradio_manager.prepareStream(station)

        if result is None:

            self._statusbar.showError(_("Playback failed"))

            return False

        if not self._playback.playStream(result["url"], result["station"]):

            self._statusbar.showError(_("Playback failed"))

            return False

        self._last_radio_station = result["station"]

        # Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu" -- set
        # here (not only in _mediaScreenClosed(origin="radio")) since
        # playRadioStation() is also reached directly, without ever
        # opening RadioBrowserScreen (RADIO key resuming the last
        # station, _startRadioMode()'s history/favorite shortcut) --
        # "Back" should still make sense in those cases too.
        self._last_source_screen = "radio"

        # Build 0009, device test round 2 -- the missing piece between
        # "Yle/Bauer EPG providers exist and are confirmed working"
        # and "a station actually shows EPG data": matches this
        # station against known Yle/Bauer stations by name and
        # registers the right provider for its real stationuuid, if
        # any matches. See finland_radio_epg_registry.py's own header
        # for why name matching (not stationuuid) and how reliable
        # it's expected to be.
        finland_radio_epg_registry.registerProvidersForStation(result["station"])

        # Build 0009, device test round 9 -- the Playlist Panel is no
        # longer reachable via EPG/INFO while streaming (see
        # activePanelPressed()'s own docstring); if the user was on it
        # for local music and then switched straight to radio, land on
        # Player immediately rather than leaving them on a panel
        # they can no longer navigate back to until it cycles there
        # again on its own.
        if self._active_panel == "playlist":

            self._active_panel = "player"

        # Build 0009, device test round 3: a real device log and
        # screenshot showed a station correctly playing from "Omat",
        # then the panel flipping to "Playlist: favorites" (empty,
        # stuck, couldn't switch away). Traced to this line: when
        # list_name wasn't given, it read cfg.radio.navigation_mode's
        # raw value ("favorites"/"history", a MODE selector) and used
        # it AS IF it were an actual favorite list's name -- no
        # favorite list is literally named "favorites", so that always
        # produced an empty list. _resolveInitialRadioListName()
        # already existed and already did this correctly (mode ->
        # real list name); this just needed to reuse it instead of
        # re-deriving it naively.
        self._radio_list_name = list_name or self._resolveInitialRadioListName()

        self._refreshRadioList(is_explicit_switch=False)

        stationuuid = station.get("stationuuid")

        self._radio_index = next(
            (i for i, entry in enumerate(self._radio_list) if entry.get("stationuuid") == stationuuid),
            0,
        )

        self._updateDisplay()

        return True

    # ------------------------------------------------------------------

    def _resolveInitialRadioListName(self) -> str:
        """
        Resolve radio.navigation_mode's "favorites"/"history" setting
        to an actual starting list name for _radio_list_name -- which,
        since device test round 3, cycles through every real favorite
        list (not just a favorites/history binary), so it needs a real
        list name, not the literal mode string.
        """

        if config_manager.get("radio.navigation_mode", "favorites") == "history":

            return "history"

        names = internetradio_manager.getFavoriteListNames()

        return names[0] if names else "history"

    # ------------------------------------------------------------------

    def _refreshRadioList(self, is_explicit_switch: bool = True) -> None:
        """
        Build 0009, device test round 8: playRadioStation() calls this
        every time ANY station starts playing, regardless of which
        list that station came from -- including while the user is
        actively browsing the History list itself in the Playlist
        Panel, where playing an entry from it (which also adds a new
        history entry -- see addHistoryEntry()) would otherwise
        immediately reshuffle the very list they're looking at right
        under their selection. Per user request ("Radion History
        listaa voisi muuttaa siten etta sita ei paiviteta silloin kun
        sita kaytetaan"), skips reloading "history" specifically when
        `is_explicit_switch` is False (playRadioStation()'s own
        incidental refresh) and the user is currently viewing it in
        the Playlist Panel with something already loaded. An explicit
        switch into History (_switchRadioList(), is_explicit_switch
        defaulting to True) always refreshes, so first viewing it
        still shows current data.
        """

        if (
            not is_explicit_switch
            and self._radio_list_name == "history"
            and self._active_panel == "playlist"
            and self._radio_list
        ):

            logger.verbose("[MainScreen] Skipping History refresh -- currently being browsed in the Playlist Panel.")

            return

        if self._radio_list_name == "history":

            self._radio_list = internetradio_manager.getHistory()

        else:

            self._radio_list = internetradio_manager.getFavorites(self._radio_list_name)

    # ------------------------------------------------------------------

    def _switchRadioList(self, direction: int = 1) -> None:
        """
        Cycle to the next/previous list in [all favorite lists...,
        "history"] (Build 0007, device test round 3 -- previously a
        binary favorites/history toggle; the user pointed out they had
        created several of their own favorite lists that this never
        reached).
        """

        lists = internetradio_manager.getFavoriteListNames() + ["history"]

        if not lists:
            return

        if self._radio_list_name in lists:

            index = (lists.index(self._radio_list_name) + direction) % len(lists)

        else:

            index = 0

        self._radio_list_name = lists[index]

        self._refreshRadioList()

        self._radio_index = 0 if self._radio_list else -1

        self._log(f"Radio navigation list switched: {self._radio_list_name}")

        if self._radio_list and 0 <= self._radio_index < len(self._radio_list):

            self._playRadioListEntry(self._radio_list[self._radio_index])

        else:

            self._statusbar.showError(_("No next track"))

    # ------------------------------------------------------------------

    def _radioStationStep(self, direction: int) -> None:

        if not self._radio_list:

            self._refreshRadioList()

        if not self._radio_list:

            self._statusbar.showError(_("No next track"))

            return

        self._radio_index = (self._radio_index + direction) % len(self._radio_list)

        self._playRadioListEntry(self._radio_list[self._radio_index])

    # ------------------------------------------------------------------

    def _playRadioListEntry(self, entry) -> None:
        """
        Play a station taken from the favorites or history list --
        history entries are stored as a lighter dict (name/stream_url/
        stationuuid) than full RadioBrowser station dicts, so this
        adapts either shape into what playStream()/prepareStream()
        expect.
        """

        if "url" in entry or "url_resolved" in entry:

            station = entry

        else:

            station = {
                "stationuuid": entry.get("stationuuid"),
                "name": entry.get("name", "Internet Radio"),
                "url": entry.get("stream_url", ""),
                "url_resolved": entry.get("stream_url", ""),
            }

        result = internetradio_manager.prepareStream(station)

        if result is None or not self._playback.playStream(result["url"], result["station"]):

            self._statusbar.showError(_("Playback failed"))

            return

        self._last_radio_station = result["station"]

        # Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu" -- see
        # playRadioStation()'s own comment for why this is set here
        # directly rather than only via _mediaScreenClosed().
        self._last_source_screen = "radio"

        # Build 0009, device test round 3 -- this pathway (UP/DOWN
        # station stepping while the Player panel is active,
        # _radioStationStep()) never registered EPG providers at all,
        # unlike playRadioStation(); only stations reached via
        # RadioBrowserScreen/PlaylistScreen picked up EPG data. Fixed
        # to match.
        finland_radio_epg_registry.registerProvidersForStation(result["station"])

        self._updateDisplay()

    # ------------------------------------------------------------------

    def _cycleLocalPlaylist(self, direction: int) -> None:
        """
        Cycle to the next/previous stored playlist (Build 0007, device
        test round 3 -- "Sama voisi toimi myös paikallisilla
        tiedostoilla, kun mainscreenissä on valittuna soittolista
        näkymä info-napilla": the same playlist-switching LEFT/RIGHT
        already does for radio favorite lists, extended to local
        PlaylistManager playlists in the favorites view). Immediately
        starts playing the newly-selected playlist's first track,
        mirroring how radio's list switch immediately plays the first
        station in the new list.
        """

        names = playlist_manager.getPlaylistNames()

        if not names:

            self._statusbar.showError(_("No next track"))

            return

        if self._current_local_playlist_name in names:

            index = (names.index(self._current_local_playlist_name) + direction) % len(names)

        else:

            index = 0

        new_name = names[index]

        queue = playlist_manager.generatePlaybackQueue(new_name)

        if not queue:

            self._statusbar.showError(_("Playback failed"))

            return

        self._log(f"Local playlist switched: {new_name}")

        if self._playback.playQueue(queue, 0):

            self._current_local_playlist_name = new_name

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Playback failed"))

    # ------------------------------------------------------------------
    # Navigation (MAINSCREEN_SPEC.md section 7)
    # ------------------------------------------------------------------

    def openBrowser(self) -> None:

        self._log("Opening BrowserScreen.")

        self.session.openWithCallback(
            self._browserClosed,
            BrowserScreen,
            self._playback,
        )

    # ------------------------------------------------------------------

    def openPlaylistScreen(self) -> None:

        self._log("Opening PlaylistScreen.")

        self.session.openWithCallback(
            lambda result=None: self._mediaScreenClosed(result, origin="playlist"),
            PlaylistScreen,
            self._playback,
        )

    # ------------------------------------------------------------------

    def openMusicLibraryScreen(self) -> None:

        self._log("Opening MusicLibraryScreen.")

        self.session.openWithCallback(
            lambda result=None: self._mediaScreenClosed(result, origin="music_library"),
            MusicLibraryScreen,
            self._playback,
        )

    # ------------------------------------------------------------------

    def openRadioBrowserScreen(self) -> None:

        self._log("Opening RadioBrowserScreen.")

        self.session.openWithCallback(
            lambda result=None: self._mediaScreenClosed(result, origin="radio"),
            RadioBrowserScreen,
            self._playback,
        )

    # ------------------------------------------------------------------

    def openPodcastScreen(self) -> None:

        self._log("Opening PodcastScreen.")

        self.session.openWithCallback(
            lambda result=None: self._mediaScreenClosed(result, origin="podcast"),
            PodcastScreen,
            self._playback,
        )

    # ------------------------------------------------------------------

    def _mediaScreenClosed(self, result=None, origin=None) -> None:
        """
        Shared close callback for PlaylistScreen/RadioBrowserScreen/
        PodcastScreen/MusicLibraryScreen (Build 0007-0010) -- all
        close(None) on EXIT and close("played") (or, for PlaylistScreen/
        BrowserScreen, ("played", playlist_name)) once they've started
        playback.

        Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu": `origin`
        identifies which of the four screens this callback instance
        belongs to (each open*Screen() method passes its own),
        recorded as self._last_source_screen only on an actual
        "played" close -- browsing away without playing anything must
        not change where a still-playing OK-menu "Back" would return
        to.
        """

        self._log("PlaylistScreen/RadioBrowserScreen/PodcastScreen/MusicLibraryScreen closed.")

        played = result == "played" or (isinstance(result, tuple) and len(result) == 2 and result[0] == "played")

        if isinstance(result, tuple) and len(result) == 2 and result[0] == "played":

            self._current_local_playlist_name = result[1]

        if played and origin is not None:

            self._last_source_screen = origin

        if played and origin == "radio":

            self._refreshRadioStateAfterExternalPlay()

        elif played and self._playback.isPlayingStream():

            # Round 249: a station started from a favorites list in
            # PlaylistScreen -- keep the active list, only learn which
            # station is playing now.
            self._refreshRadioStateAfterExternalPlay(switch_list=False)

        self._applyUiSettings()

        self._updateDisplay()

    # ------------------------------------------------------------------

    def _refreshRadioStateAfterExternalPlay(self, switch_list: bool = True) -> None:
        """
        Device test round 26 -- bug: selecting a station from
        RadioBrowserScreen's own search (not History/Favorites
        navigation) played the right audio (RadioBrowserScreen plays
        it directly, with its own PlaybackController calls, then just
        close("played")) but MainScreen's own display never updated
        to match -- it kept showing whatever station _radio_list/
        _radio_index last pointed at (History's previous entry, most
        commonly), since nothing had told MainScreen a *different*
        station was now playing. playRadioStation() already refreshes
        this state correctly on every OTHER path that starts radio
        playback (RADIO key, favorites/history navigation, the
        startup chooser) -- RadioBrowserScreen's own direct-play path
        was the one gap.

        User's own diagnosis was exactly right ("ollaan historia-
        soittolistalla") and their own suggested fix -- add the
        station to the front of the History list -- turns out to
        already happen automatically and unconditionally on every
        single play, regardless of source (internetradio_manager.
        prepareStream() always calls addHistoryEntry(), which always
        inserts at index 0 -- confirmed by reading it, not assumed).
        So the real fix isn't adding it to History (already there);
        it's making MainScreen actually look there afterward. Switches
        the active navigation list to History (guaranteed to contain
        the just-played station, right at the front) and points
        _radio_index/_last_radio_station at it -- same shape of
        refresh playRadioStation() itself already does, just reached
        from this different close-callback path too.
        """

        if not switch_list:

            # Round 250: the station boxes and the information panel show
            # _radio_list[_radio_index], so the index must point at the
            # station that is playing now; if it is not in the active list
            # (e.g. played from another favorites list), fall back to History.
            prepared = internetradio_manager.getLastPrepared()

            uuid = prepared["station"].get("stationuuid") if prepared else None

            index = -1

            if uuid:

                for position, entry in enumerate(self._radio_list or []):

                    if entry.get("stationuuid") == uuid:

                        index = position

                        break

            if index >= 0:

                self._radio_index = index

            else:

                switch_list = True

        if switch_list:

            self._radio_list_name = "history"

            self._refreshRadioList(is_explicit_switch=True)

            self._radio_index = 0 if self._radio_list else -1

            if self._radio_list:

                self._last_radio_station = self._radio_list[0]

        # Round 249: the screen that started playback prepared the full
        # (enriched) station; prefer it over the lighter history entry
        # so the favicon, EPG and station details match what is playing.
        prepared = internetradio_manager.getLastPrepared()

        if prepared and prepared.get("url") == self._playback.getCurrentFile():

            self._last_radio_station = prepared["station"]

            self._cover_file = None

            finland_radio_epg_registry.registerProvidersForStation(prepared["station"])

    # ------------------------------------------------------------------

    def _browserClosed(self, result=None) -> None:

        self._log("BrowserScreen closed.")

        # Build 0010 -- BrowserScreen's new Playlist column can now
        # start playback from a genuinely stored playlist too (not
        # just folder/file-based playback as before), closing with
        # ("played", playlist_name) exactly like PlaylistScreen's own
        # convention (_mediaScreenClosed()) so the top label can show
        # the playlist name and LEFT/RIGHT favorites-view cycling
        # keeps working. Directory/file-based playback still closes
        # with a bare "played" (or None on EXIT/MENU without playing),
        # in which case the previous behaviour is unchanged: clear any
        # stale playlist name so _updateTopLabel() falls back to
        # showing the folder name instead.
        played = result == "played" or (isinstance(result, tuple) and len(result) == 2 and result[0] == "played")

        if isinstance(result, tuple) and len(result) == 2 and result[0] == "played":

            self._current_local_playlist_name = result[1]

        else:

            self._current_local_playlist_name = None

        if played:

            # Build 0010, BUILD_0010_PLAN.md "MainScreen OK Menu" --
            # File Browser is always "browser" regardless of which
            # column (Directories/Files/Playlist) started playback.
            self._last_source_screen = "browser"

        self._applyUiSettings()

        self._updateDisplay()

    # ------------------------------------------------------------------

    def openSettings(self) -> None:

        self._log("Opening SettingsScreen.")

        self.session.openWithCallback(self._childScreenClosed, SettingsScreen)

    # ------------------------------------------------------------------

    def _childScreenClosed(self, action_id=None) -> None:
        """
        Called when SettingsScreen closes.

        Round 136: previously also called when PlaybackInfoScreen or
        DeveloperScreen closed -- both removed (see this method's own
        callers' own round 136 comments for the full removal).

        Round 190, per direct request (Main Menu removed entirely --
        see menuPressed()'s own round 190 comment): SettingsScreen's
        own MENU key no longer opens Main Menu either (there is no
        Main Menu to open any more, and going "to Settings" from
        Settings makes no sense), so it can now only ever close with
        `None` (a normal EXIT) -- the old "forward a Main Menu
        action_id via _mainMenuCallback()" branch this method used to
        have is gone along with openMainMenu()/_mainMenuCallback()
        themselves; `action_id` is accepted but always ignored now,
        kept only so this still works as an ordinary
        openWithCallback() target regardless of what SettingsScreen
        actually passes to self.close().
        """

        self._log("Returning to MainScreen.")

        self._applyUiSettings()

        self._updateDisplay()

# End of Part 3
    # ------------------------------------------------------------------
    # Playback Helpers
    # ------------------------------------------------------------------

    def _resume(self) -> None:

        if self._playback.resume():

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Resume failed"))

    # ------------------------------------------------------------------

    def _replayCurrent(self) -> None:
        """
        Build 0009, device test round 12: now also handles Internet
        Radio -- previously always called self._playback.play(filename),
        the local-file method, which for a stream URL would create a
        service reference directly and skip playRadioStation()'s own
        logic entirely (re-resolving the URL fresh via
        prepareStream(), which matters since the old URL may no
        longer be valid after a stop, EPG provider registration,
        history/favicon enrichment). Needed once okPressed() started
        stopping (rather than pausing) radio streams -- see its own
        docstring for why.
        """

        # 1.5.016: only the CURRENT media decides. The old "or self._last_radio_station is not None" made STOP then
        # PLAY restart the last radio station after local music or a podcast had been played in between.
        if self._playback.isPlayingStream():

            if self._last_radio_station is None:
                return

            if self.playRadioStation(self._last_radio_station, list_name=self._radio_list_name):

                self._updateDisplay()

            else:

                self._statusbar.showError(_("Playback failed"))

            return

        filename = self._playback.getCurrentFile()

        if not filename:
            return

        if self._playback.play(filename):

            self._updateDisplay()

        else:

            self._statusbar.showError(_("Playback failed"))

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def closePlayer(self) -> None:
        """
        Close MediaPlayer3 and return to TV (MAINSCREEN_SPEC.md
        section 6, EXIT).
        """

        self._log("Closing")

        try:
            self._refresh_timer.stop()

        except Exception as error:

            self._log(f"Error while stopping refresh timer: {error}")

        try:
            background_tasks.cancelAll()
            song_identifier.cancel()
            song_submitter.cancel()
        except Exception as error:
            self._log(f"Error while cancelling background tasks: {error}")

        try:
            recording_manager.stopAndWait()

        except Exception as error:

            self._log(f"Error while stopping recording: {error}")

        try:
            self._playback.stop()

        except Exception as error:

            self._log(f"Error while stopping playback: {error}")

        try:
            self._playback.cleanup()

        except Exception as error:

            self._log(f"Playback cleanup failed: {error}")

        self._log("Closed")

        self.close()

    # ------------------------------------------------------------------

    def cleanup(self) -> None:
        """
        Explicit cleanup, called during shutdown when required.
        """

        self.closePlayer()

    # ------------------------------------------------------------------

    def __repr__(self) -> str:

        return f"MainScreen(initialized={self._initialized})"


# ==============================================================================
#
# Build Notes
#
# Build 0004 introduces MainScreen as the application's primary window,
# replacing Build 0003's Browser. MainScreen responsibilities:
#
#   - Playback user interface and status display
#   - Remote control handling
#   - Opening BrowserScreen, Main Menu, PlaybackInfoScreen,
#     SettingsScreen and DeveloperScreen
#
# MainScreen is intentionally NOT responsible for:
#
#   - Directory browsing (BrowserScreen)
#   - Playback implementation (PlaybackController / ServiceController)
#   - Platform compatibility (Compatibility)
#
# MainScreen owns the single PlaybackController instance for the whole
# application and hands it to every Screen that needs to read or
# request playback, so state remains consistent across navigation.
#
# Build 0005 adds a graphical progress bar, elapsed/remaining time,
# queue position display and Previous/Next Track handling, driven by a
# 1-second eTimer that calls PlaybackController.tick() -- see
# PLAYBACK_QUEUE_SPEC.md and PLAYBACK_CONTROLLER_SPEC.md.
#
# ==============================================================================


# ==============================================================================
# End of file
# ==============================================================================
