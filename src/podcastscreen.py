# ==============================================================================
#
# MediaPlayer3
#
# File        : podcastscreen.py
#
# Description :
#
#     PodcastScreen
#
#     Podcast discovery, subscription management and episode
#     browsing/playback (PODCAST_SCREEN_SPEC.md). Three navigable
#     columns: Available Podcasts | Subscribed Podcasts | Episodes.
#
#     Structurally mirrors RadioBrowserScreen closely (same
#     LEFT/RIGHT column-focus model, ChoiceBox action menus,
#     VirtualKeyBoard search, PAGE_STEP for CHANNEL UP/DOWN) --
#     RadioBrowserScreen is explicitly the reference model
#     BUILD_0010_PLAN.md names for this screen's three-column
#     browsing. Column-header highlighting reuses MainScreen's own
#     confirmed-safe pattern from Build 0009 (two overlapping
#     background-colour rectangles per header, toggled with
#     hide()/show(), never a runtime widget recolour) -- extended
#     here with a second colour tier for inactive headers
#     (BUILD_0010_PLAN.md "Visual Refinement": "Inactive header rows
#     shall use a light blue background", "Active header row shall
#     continue to use the existing blue highlight").
#
#     PodcastScreen does not implement podcast business logic (that's
#     podcast_manager.py) and does not talk to the Podcast Index API
#     directly (that's podcast_providers/podcastindex/) --
#     PODCAST_SCREEN_SPEC.md "Purpose".
#
# Implements :
#
#     PODCAST_SCREEN_SPEC.md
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
# 2026-08-09  Build 0010 (round 3)
#   - Initial version. Structure and interaction model confirmed via
#     stub-environment testing; not yet exercised on real hardware
#     (no device test round yet for Build 0010).
# ------------------------------------------------------------------------------

"""
podcastscreen -- three-column podcast browser (Available Podcasts |
Subscribed Podcasts | Episodes), per PODCAST_SCREEN_SPEC.md.
"""

from __future__ import annotations

import os

from enigma import ePicLoad, eTimer

from Components.ActionMap import ActionMap, HelpableActionMap
from Components.AVSwitch import AVSwitch
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.Sources.StaticText import StaticText
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

from .compatibility import compatibility
from .config import config_manager
from .ffprobe_helper import isAvailable as ffprobe_available, probe as ffprobe_probe
from .guide_manager import guide_manager
from .guide_screen import GuideScreen
from . import background_tasks
from .localization import _, getCurrentLanguage
from .logger import logger
from .paths import BUTTON_ICON_PATH
from .playlist_manager import playlist_manager
from .podcast_manager import podcast_manager
from .recording_manager import recording_manager
from .skin import resolve_skin_asset_path, to_opaque_skin_color

COLUMNS = ("available", "subscribed", "episodes")

# Device test round 56 -- background-image variant/tier system, a
# copy of MusicLibraryScreen's own (round 39/46), matching the same
# "reuse Music Library's images and colours" pattern already used for
# RadioBrowserScreen (round 54) and BrowserScreen (round 55).
PODCAST_SKIN_VARIANTS = ("light", "dark", "test_skin", "vintage_radio", "jukebox")

PODCAST_DEFAULT_SKIN_VARIANT = "light"

PODCAST_SKIN_PALETTES = {
    "light": {
        "panel_background_color": "#F9F9F9",
        "list_background_color": "#EAEAEA",
        "panel_text_color": "#1A1A1A",
        "header_inactive_fg": "#1E2334",
        "header_active_fg": "#036DFA",
        "hint_fg": "#036DFA",
        "info_label_fg": "#036DFA",
        "selected_row_bg": "#A491FB",
        "selected_row_fg": "#1A1A1A",
    },
    "dark": {
        "panel_background_color": "#1C202B",
        "list_background_color": "#161922",
        "panel_text_color": "#F0F0F0",
        "header_inactive_fg": "#F0F0F0",
        "header_active_fg": "#FFFFFF",
        "hint_fg": "#F0F0F0",
        "info_label_fg": "#7B9FE0",
        "selected_row_bg": "#2B2F39",
        "selected_row_fg": "#C7AC4E",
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

# Round 149, per direct request ("test_skinin muiden ikkunoiden
# väriteema mainscreenin mukaiseksi"): see browserscreen.py's own
# round 149 comment for the full reasoning.
PODCAST_SKIN_PALETTES["test_skin"] = {
    "panel_background_color": "#1C1610",
    "list_background_color": "#161108",
    "panel_text_color": "#E8A24C",
    "header_inactive_fg": "#C08A45",
    "header_active_fg": "#FFC978",
    "hint_fg": "#FFC978",
    "info_label_fg": "#FFC978",
    "selected_row_bg": "#C08A45",
    "selected_row_fg": "#1A1206",
}

# Round 155, per direct request: independent copy, see mainscreen.py's
# own round 155 comment for the full reasoning.
PODCAST_SKIN_PALETTES["vintage_radio"] = {
    "panel_background_color": "#1C1610",
    "list_background_color": "#161108",
    "panel_text_color": "#E8A24C",
    "header_inactive_fg": "#C08A45",
    "header_active_fg": "#FFC978",
    "hint_fg": "#FFC978",
    "info_label_fg": "#FFC978",
    "selected_row_bg": "#C08A45",
    "selected_row_fg": "#1A1206",
}

# 1.5.009: Jukebox palette: cream panels in the chrome/neon frame, dark brown text, neon-blue active
# tab text, blue hints -- the same look as the main screen (the pictures are resources/skins/jukebox).
PODCAST_SKIN_PALETTES["jukebox"] = {
    "panel_background_color": "#ECC58E",
    "list_background_color": "#DDB377",
    "panel_text_color": "#1A1208",
    "header_inactive_fg": "#1A1208",
    "header_active_fg": "#4FB4FF",
    "hint_fg": "#0B4BB5",
    "info_label_fg": "#0B4BB5",
    "selected_row_bg": "#4C270E",
    "selected_row_fg": "#FFE3B0",
}


# Round 230: languages offered by the BLUE language picker. Names are
# shown in each language's own name (so they need no translation).
# Codes match Podcast Index's own "lang" values.
PODCAST_LANGUAGE_CHOICES = (
    ("en", "English"),
    ("fi", "Suomi"),
    ("sv", "Svenska"),
    ("no", "Norsk"),
    ("da", "Dansk"),
    ("de", "Deutsch"),
    ("es", "Español"),
    ("fr", "Français"),
    ("it", "Italiano"),
    ("nl", "Nederlands"),
    ("pt", "Português"),
    ("pl", "Polski"),
    ("et", "Eesti"),
    ("ru", "Русский"),
)


# Round 235, per direct request ("Kun tulee podcast luetteloon takaisin
# ... siellä voisi näkyä sama hakutulos kuin edellisellä kerralla,
# kuten radiollakin toimii"): the Available column's last list is kept
# for the rest of the session (module-level, like RadioBrowserScreen's
# own _last_search_name) and restored when the screen is opened again.
_last_available_state = {
    "podcasts": [],
    "query": "",
    "popular_label": "",
    "index": 0,
}


def _resolvePodcastSkinVariant() -> str:

    variant = config_manager.get("appearance.skin", PODCAST_DEFAULT_SKIN_VARIANT)

    if variant not in PODCAST_SKIN_VARIANTS:
        return PODCAST_DEFAULT_SKIN_VARIANT

    return variant


def _resolvePodcastResolutionTier(screen_width: int) -> str:

    return "hd" if screen_width >= 1000 else "sd"


# CHANNEL UP/DOWN page-step, matching RadioBrowserScreen's own
# PAGE_STEP convention for long lists.
PAGE_STEP = 15

# Device test round 29 -- matches RadioBrowserScreen's own
# CODEC_LOG_DEBOUNCE_MS exactly (same reasoning: long enough that
# scrolling through episodes doesn't fire a probe per episode passed
# through, short enough to still feel responsive once the user stops).
EPISODE_CODEC_DEBOUNCE_MS = 700

# How long a codec-check failure warning stays in the "status" line
# before reverting to whatever it would normally show.
EPISODE_CODEC_WARNING_MS = 4000


def _formatDuration(seconds) -> str:
    """
    Format an episode duration (seconds, possibly None/non-numeric --
    Podcast Index doesn't guarantee this field) as "H:MM:SS" or
    "M:SS". Returns "" for anything unusable rather than raising.
    """

    try:
        total_seconds = int(seconds)

    except (TypeError, ValueError):

        return ""

    if total_seconds <= 0:
        return ""

    hours, remainder = divmod(total_seconds, 3600)

    minutes, secs = divmod(remainder, 60)

    if hours:

        return f"{hours}:{minutes:02d}:{secs:02d}"

    return f"{minutes}:{secs:02d}"


def _formatPublished(timestamp) -> str:
    """
    Format an episode's publication date (Podcast Index gives a Unix
    timestamp) as "YYYY-MM-DD". Returns "" for anything unusable.
    """

    try:
        from datetime import datetime

        return datetime.fromtimestamp(int(timestamp)).strftime("%Y-%m-%d")

    except (TypeError, ValueError, OSError, OverflowError):

        return ""


class PodcastScreen(Screen, HelpableScreen):
    """
    Podcast discovery, subscriptions and episode browsing
    (PODCAST_SCREEN_SPEC.md).
    """

    SPECIFICATION_VERSION = "0.1"

    # Device test round 56 -- changed from 700x540 to 1672x941,
    # matching MusicLibraryScreen's own round 39 reasoning.
    DESIGN_WIDTH = 1672
    DESIGN_HEIGHT = 941

    # ------------------------------------------------------------------

    def _buildSkin(self, width: int, height: int) -> str:
        """
        Device test round 56 -- reuses MusicLibraryScreen's own
        background-image approach exactly (per direct request: same
        pattern already used for RadioBrowserScreen/BrowserScreen).
        Icons: available->headphones, subscribed->checkmark,
        episodes->microphone, cropped from the user's own Podcasts
        mockup. New "info" widget shows the currently selected
        podcast's or episode's own description (falls back to a
        "press INFO to search" hint when nothing is available), per
        direct request -- this screen never had a description display
        before.
        """

        sx = width / PodcastScreen.DESIGN_WIDTH
        sy = height / PodcastScreen.DESIGN_HEIGHT

        self._screen_width = width

        self._screen_height = height

        self._skin_variant = _resolvePodcastSkinVariant()

        palette = PODCAST_SKIN_PALETTES[self._skin_variant]

        panel_background_color = to_opaque_skin_color(palette["panel_background_color"])
        panel_text_color = palette["panel_text_color"]

        # Round 151, per direct request: see browserscreen.py's own
        # round 151 comment for the full reasoning -- same fix, same
        # scope (test_skin only).
        if self._skin_variant in ("test_skin", "vintage_radio", "jukebox"):

            scrollbar_bg = "#3A2E1A"

            info_background_attr = 'transparent="1"'

        else:

            scrollbar_bg = "#E0E0E0"

            info_background_attr = f'backgroundColor="{panel_background_color}"'

        def rect(x, y, w, h):
            return f'position="{int(x * sx)},{int(y * sy)}" size="{int(w * sx)},{int(h * sy)}"'

        def font(size):
            return f'font="Bold;{max(10, int(size * sx))}"'

        # Round 192, per direct request: see browserscreen.py's own
        # round 192 comment for the full reasoning -- same two-row
        # system_skin hint bar, adapted to this screen's own
        # genuinely-bound colour keys (only RED/GREEN/YELLOW -- BLUE
        # isn't bound here, confirmed by grepping this screen's own
        # actions dict, so no blue buttonTemplatePanel() call is made).
        # Round 204, per direct request ("Seuraavaksi voidaan
        # muuttaa system skin sellaisenaan ligt skiniin ja tehda
        # siita myos tumma versio dark-skiniin" -- adopt system_
        # skin's own two-row hint bar as Light's new default
        # layout, and build an equivalent for Dark too): light and
        # dark now route into this same branch. Their own
        # resources/skins/{light,dark}/{hd,sd}/*.png background
        # files were regenerated this round to match -- the exact
        # same geometric transformation already used to build
        # system_skin's own images from Light's (round 193),
        # verified against system_skin's own shipped files and
        # applied losslessly (a byte-identical flat run in each
        # content panel's own background was trimmed, not any
        # visible content). system_skin itself is intentionally
        # left in this condition too, not yet removed: the user
        # asked for it to be removed only once both Light's and
        # Dark's new two-row layouts are confirmed working on a
        # real device.
        # Round 229, per direct request ("Korvataan Vintagen
        # taustakuvat light skinin taustakuvilla ... ja lisätään
        # toinen alareunan ohjerivi käyttöön, kuten light skinissä"):
        # Vintage Radio now takes this same two-row hint bar branch
        # as Light/Dark -- its own resources/skins/vintage_radio/
        # background images were replaced this round with the Dark
        # skin's (the two-row-layout derivation of Light's, already
        # recoloured to the exact colours Vintage's own images had).
        if self._skin_variant in ("light", "dark", "vintage_radio"):

            hint_color = palette["hint_fg"]

            # Round 208, per direct request ("Nayta ylempi ohjerivi
            # (Oletuksena: Kylla)" -- let the user hide the upper
            # text row above the colour-button row): mirrors
            # mainscreen.py's own round 208 addition exactly -- see
            # its comment there for the full reasoning. The colour-
            # button row itself is untouched either way.
            show_hint_text = config_manager.get("ui.show_hint_text_row", True)

            def buttonTemplatePanel(color_name, x, y, width=280):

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

            def bundledIcon(name, x_px, y):

                path = os.path.join(BUTTON_ICON_PATH, f"key_{name}.png")
                return (
                    f'<widget name="hint_icon_{name}" '
                    f'position="{int(x_px)},{int(y * sy)}" '
                    f'size="35,25" '
                    f'pixmap="{path}" alphatest="blend" transparent="1"/>'
                )

            column_x = [96, 437, 779, 1120]
            x_ok, x_menu, x_info, x_help = column_x

            icon_w, icon_h = 35, 25
            icon_gap = 6
            cluster_width = icon_w * 5 + icon_gap * 4
            right_margin = 40
            x_icon_ok = max(0, width - right_margin - cluster_width)
            x_icon_menu = x_icon_ok + icon_w + icon_gap
            x_icon_info = x_icon_menu + icon_w + icon_gap
            x_icon_help = x_icon_info + icon_w + icon_gap
            x_icon_exit = x_icon_help + icon_w + icon_gap

            x_exit = (x_icon_ok / sx) if sx else x_icon_ok

            hint_text_row_xml = f"""
            <widget name="hint_text_ok"
                    {rect(x_ok, 846, 210, 35)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(x_menu, 846, 300, 35)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(x_info, 846, 300, 35)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_help"
                    {rect(x_help, 846, 210, 35)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(x_exit, 846, 190, 35)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>
            """ if show_hint_text else ""

            hint_bar_xml = f"""
            {hint_text_row_xml}

            {buttonTemplatePanel("red", x_ok, 881)}

            {buttonTemplatePanel("green", x_menu, 881)}

            {buttonTemplatePanel("yellow", x_info, 881)}

            {buttonTemplatePanel("blue", x_help, 881, width=260)}

            {bundledIcon("ok", x_icon_ok, 881)}

            {bundledIcon("menu", x_icon_menu, 881)}

            {bundledIcon("info", x_icon_info, 881)}

            {bundledIcon("help", x_icon_help, 881)}

            {bundledIcon("exit", x_icon_exit, 881)}
            """

        else:

            hint_bar_xml = f"""
            <widget name="hint_text_leftright"
                    {rect(89, 874, 249, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_updown"
                    {rect(366, 874, 200, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_ok"
                    {rect(616, 874, 159, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(825, 874, 141, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_help"
                    {rect(1016, 874, 128, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(1182, 874, 163, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(1395, 874, 155, 63)}
                    font="Bold;{max(10, int(20 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>
            """

        return f"""
        <screen name="MediaPlayer3PodcastScreen"
                position="0,0"
                size="{width},{height}"
                backgroundColor="{panel_background_color}"
                title="MediaPlayer3 - Podcasts">

            <!-- Round 96: same zPosition fix as MainMenu/
                 LyricsFullscreenScreen's own round 95/96 fix for a
                 title flashing then hiding behind this background
                 once its own async decode completes; explicit,
                 permanent z-order pin, immune to decode timing. -->
            <widget name="background"
                    position="0,0"
                    size="{width},{height}"
                    zPosition="-1"
                    alphatest="blend"/>

            <widget name="status"
                    {rect(60, 19, 1550, 55)}
                    {font(34)}
                    halign="center"
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="warning"
                    {rect(60, 19, 1550, 55)}
                    {font(28)}
                    halign="center"
                    valign="center"
                    backgroundColor="#B00000"
                    foregroundColor="#FFFFFF"/>

            <widget name="available_title_normal"
                    {rect(115, 80, 403, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="available_title_active"
                    {rect(115, 80, 403, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="subscribed_title_normal"
                    {rect(632, 80, 442, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="subscribed_title_active"
                    {rect(632, 80, 442, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="episodes_title_normal"
                    {rect(1187, 80, 423, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="episodes_title_active"
                    {rect(1187, 80, 423, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="available_list"
                    {rect(40, 138, 498, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="subscribed_list"
                    {rect(557, 138, 537, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="episodes_list"
                    {rect(1112, 138, 518, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="info"
                    {rect(60, 702, 1550, 130)}
                    {font(22)}
                    foregroundColor="{panel_text_color}"
                    {info_background_attr}/>

            {hint_bar_xml}

        </screen>
        """

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def __init__(self, session, playback_controller=None):

        width, height = compatibility.getDesktopSize(self.DESIGN_WIDTH, self.DESIGN_HEIGHT)

        self.skin = self._buildSkin(width, height)

        Screen.__init__(self, session)

        HelpableScreen.__init__(self)

        self.session = session

        self._playback = playback_controller

        self._focus = "available"

        self._search_query = ""

        # Round 230: status text while the Available column shows a
        # "popular podcasts" list rather than search results.
        self._popular_label = ""

        self._available_podcasts = list(_last_available_state["podcasts"])

        self._search_query = _last_available_state["query"]

        self._popular_label = _last_available_state["popular_label"]

        self._subscribed_podcasts = []

        self._episodes = []

        # Build 0010 -- the podcast whose episodes are currently
        # loaded into the Episodes column, and which column it came
        # from -- PODCAST_SCREEN_SPEC.md "The selected podcast remains
        # the current podcast while the user moves between columns."
        self._current_podcast_id = None

        self._current_podcast_title = ""

        # Device test round 29 -- same debounced ffprobe check
        # RadioBrowserScreen already has (CODEC_LOG_DEBOUNCE_MS there),
        # per direct request ("Sama voisi olla myos podcastien jaksoja
        # selatessa"). No dedicated info-panel widget exists here the
        # way RadioBrowserScreen has one, so this screen only logs and
        # shows a failure warning via the existing "status" line
        # (auto-reverting) -- see _checkSelectedEpisodeCodec()'s own
        # docstring for the fuller reasoning.
        self._episode_codec_timer = eTimer()

        self._episode_codec_timer.callback.append(self._checkSelectedEpisodeCodec)

        self._episode_codec_revert_timer = eTimer()

        self._episode_codec_revert_timer.callback.append(self._hideEpisodeWarning)

        # Round 242: shows an episode download's progress on the top
        # line while one runs (restores the normal line when it ends).
        self._download_status_shown = False

        self._download_timer = eTimer()

        self._download_timer.callback.append(self._onDownloadTick)

        self._download_timer.start(1000, False)

        self.onClose.append(self._download_timer.stop)

        self._initialized = False

        self._log("Created")

        self._initialize()

    # ------------------------------------------------------------------

    def _log(self, message: str) -> None:

        logger.info("[Podcast] %s", message)

    # ------------------------------------------------------------------

    def _initialize(self) -> None:

        self._log("Initializing")

        self["background"] = Pixmap()

        self._background_picload = ePicLoad()

        compatibility.connectPictureDataSignal(self._background_picload, self._onBackgroundImageDecoded)

        self._background_pixmap_cache = {}

        # Device test round 62 -- guards against starting a second
        # concurrent decode while one is already running.
        self._background_decode_in_progress = False

        self["status"] = background_tasks.makeHeaderLabel("")

        background_tasks.watchHeader(self, "status")

        self.onClose.append(lambda: background_tasks.cancelOwner(self))
        self["warning"] = Label("")
        self["warning"].hide()

        for column_name in COLUMNS:

            self[f"{column_name}_title_normal"] = Label("")
            self[f"{column_name}_title_active"] = Label("")
            self[f"{column_name}_title_active"].hide()
            self[f"{column_name}_list"] = MenuList([])

        # Device test round 56 -- new: shows the currently selected
        # podcast's or episode's own description (falls back to a
        # "press INFO to search" hint), per direct request. Didn't
        # exist before this round.
        self["info"] = Label("")

        self["hint_text_leftright"] = Label(_("LEFT/RIGHT: Column"))
        self["hint_text_updown"] = Label(_("UP/DOWN: Move"))
        self["hint_text_ok"] = Label(_("OK: Actions"))
        self["hint_text_info"] = Label(_("INFO: Information"))
        self["hint_text_help"] = Label(_("HELP: Help"))
        # Round 190: "MENU: Settings" -- menuPressed() now opens
        # SettingsScreen directly, Main Menu is gone.
        self["hint_text_menu"] = Label(_("MENU: Settings"))
        self["hint_text_exit"] = Label(_("EXIT: Back"))

        # Round 192, per direct request: see browserscreen.py's own
        # round 192 comment -- feed system_skin's own new colour-
        # button row. Text matches greenPressed()/redPressed()/
        # searchPressed()'s own existing "subscribe"/"unsubscribe"/
        # "search" help descriptions. No key_blue -- BLUE isn't bound
        # on this screen.
        self["key_red"] = StaticText(_("Unsubscribe"))
        self["key_green"] = StaticText(_("Subscribe/Add"))
        self["key_yellow"] = StaticText(_("Search"))
        # Round 230, per direct request: BLUE picks the language used
        # for popular podcasts and search results.
        self["key_blue"] = StaticText(_("Language"))

        # Round 192: see browserscreen.py's own round 192 comment --
        # mainscreen.py's own round 167 precedent (a skin.SkinError
        # crash) requires a matching self["hint_icon_<name>"]
        # component for each of system_skin's own new bundledIcon()
        # widgets.
        self["hint_icon_ok"] = Pixmap()
        self["hint_icon_menu"] = Pixmap()
        self["hint_icon_info"] = Pixmap()
        self["hint_icon_help"] = Pixmap()
        self["hint_icon_exit"] = Pixmap()

        self._subscribed_podcasts = podcast_manager.getSubscriptions()

        actions = {
            "ok": self.okPressed,
            "cancel": self.exitPressed,
            "left": self.focusPrevious,
            "right": self.focusNext,
            "up": self.moveUp,
            "down": self.moveDown,
            "menu": self.menuPressed,
            # Round 132, per direct request: EPG/INFO used to open
            # search directly; moved to YELLOW so EPG/INFO can
            # consistently open this screen's own help content
            # instead, matching every other screen.
            "yellow": self.yellowPressed,
            "blue": self.bluePressed,
            # Round 146, per direct request (colour-button audit):
            # GREEN subscribes (Available column) or adds to a
            # playlist (Episodes column); RED unsubscribes (Subscribed
            # column) -- see greenPressed()'s/redPressed()'s own
            # docstrings for the full per-column reasoning.
            "green": self.greenPressed,
            "red": self.redPressed,
        }

        for action_name in compatibility.getChannelUpKeyActionNames():
            actions[action_name] = self.pageUp

        for action_name in compatibility.getChannelDownKeyActionNames():
            actions[action_name] = self.pageDown

        for action_name in compatibility.getInfoKeyActionNames():
            actions[action_name] = self.infoPressed

        for action_name in compatibility.getHelpKeyActionNames():

            # Round 156, per direct request/device log: "displayHelpLong"
            # is excluded the same way as "displayHelp" -- a real device
            # log showed both registered on the same HelpActions context
            # for the same physical HELP key on some images, so leaving
            # it bound here let it win that key over the native handler.
            # See mainscreen.py's own round 156 comment for the full story.
            if action_name in ("displayHelp", "displayHelpLong"):

                continue

            actions[action_name] = self.infoPressed

        contexts = [
            "OkCancelActions",
            "ColorActions",
            "DirectionActions",
            "MediaPlayerActions",
            "MenuActions",
            "InfoActions",
            "InfobarActions",
            "InfobarBouquetActions",
            "InfobarEPGActions",
            "HelpActions",
        ]

        help_text_by_handler = {
            self.okPressed: _("open the actions menu"),
            self.exitPressed: _("go back"),
            self.focusPrevious: _("move to the previous column"),
            self.focusNext: _("move to the next column"),
            self.moveUp: _("move up"),
            self.moveDown: _("move down"),
            self.menuPressed: _("open settings"),
            self.pageUp: _("page up"),
            self.pageDown: _("page down"),
            self.yellowPressed: _("search or fetch popular podcasts"),
            self.bluePressed: _("choose the podcast language"),
            self.greenPressed: _("subscribe, or add episode to a playlist"),
            self.redPressed: _("unsubscribe"),
            self.infoPressed: _("show information about this screen"),
        }

        try:

            helpable_actions = {
                action_name: (handler, help_text_by_handler.get(handler, ""))
                for action_name, handler in actions.items()
            }

            self["actions"] = HelpableActionMap(self, contexts, helpable_actions, -1)

        except Exception as error:

            logger.warning(f"[PodcastScreen] HelpableActionMap unavailable, falling back to plain ActionMap: {error}")

            self["actions"] = ActionMap(contexts, actions, -1)

        self._updateDisplay()

        # Round 235: put the selection back where it was last time.
        restored_index = _last_available_state["index"]

        if self._available_podcasts and 0 < restored_index < len(self._available_podcasts):

            self["available_list"].moveToIndex(restored_index)

            self._updateDisplay()

        self._initialized = True

        self._log("Ready")

    # ------------------------------------------------------------------
    # Display
    # ------------------------------------------------------------------

    def _updateDisplay(self) -> None:

        self["available_list"].setList(
            [podcast.get("title", "?") for podcast in self._available_podcasts]
        )

        self["subscribed_list"].setList(
            [podcast.get("title", "?") for podcast in self._subscribed_podcasts]
        )

        self["episodes_list"].setList(
            [self._formatEpisodeEntry(episode) for episode in self._episodes]
        )

        titles = {
            "available": _("Available"),
            "subscribed": _("Subscribed Podcasts"),
            "episodes": _("Episodes"),
        }

        for column_name, title_text in titles.items():

            # Device test round 57 -- the "> " marker removed: the
            # background image's own colour already distinguishes the
            # active column, and the marker's extra characters were
            # causing the title to wrap onto two lines when selected
            # (confirmed directly from the user's own screenshot).

            self[f"{column_name}_title_normal"].setText(title_text)

            self[f"{column_name}_title_active"].setText(title_text)

        self._updateColumnHighlighting()

        self._updateInfoDescription()

        self._refreshStatusLine()

    # ------------------------------------------------------------------

    def _refreshStatusLine(self) -> None:
        """The top line: search/popular result summary, or the screen's name."""

        if self._search_query:

            self["status"].setText(
                _("Search: {0} ({1} podcasts)").format(self._search_query, len(self._available_podcasts))
            )

        elif self._popular_label:

            self["status"].setText(self._popular_label)

        else:

            # Build 0010, device test round 7 -- user request:
            # "Ylhäällä voisi lukea mikä ikkuna on kyseessä." Idle
            # (no active search) previously left this blank; shows
            # this screen's own name now instead, reusing the exact
            # "Podcasts" string MainMenu's own entry already uses.
            self["status"].setText(_("Podcasts"))

    # ------------------------------------------------------------------

    def _updateInfoDescription(self) -> None:
        """
        Device test round 56 -- shows the currently selected podcast's
        or episode's own "description" field (already fetched by
        podcast_providers/podcastindex/podcastindex_provider.py for
        both feeds and episodes, just never displayed anywhere before
        this round) in the new "info" widget, matching whichever
        column currently has focus. Falls back to a "press INFO to
        search" hint whenever there's nothing to show -- the focused
        list is empty (the case explicitly named in the request: no
        podcasts visible yet), the selection index is out of range, or
        the selected entry's own description is blank.
        """

        source = {
            "available": self._available_podcasts,
            "subscribed": self._subscribed_podcasts,
            "episodes": self._episodes,
        }.get(self._focus, [])

        index = self[f"{self._focus}_list"].getSelectedIndex()

        description = ""

        if source and 0 <= index < len(source):

            description = podcast_manager.cleanDescription(source[index].get("description") or "")

        # 1.4.010: an episode's info text starts with its publishing date
        if self._focus == "episodes" and source and 0 <= index < len(source):

            published = _formatPublished(source[index].get("published"))

            if published:

                description = f"{published}\n{description}" if description else published

        if description:

            self["info"].setText(description)

        else:

            self["info"].setText(_("Press YELLOW to search or OK to add"))

    # ------------------------------------------------------------------

    def _formatEpisodeEntry(self, episode) -> str:

        title = episode.get("title", "?")

        duration_text = _formatDuration(episode.get("duration"))

        published_text = _formatPublished(episode.get("published"))

        details = " / ".join(part for part in (published_text, duration_text) if part)

        if details:

            return f"{title} ({details})"

        return title

    # ------------------------------------------------------------------

    def _updateColumnHighlighting(self) -> None:
        """
        Device test round 56 -- the active/inactive column-header
        colouring now lives in one of three pre-rendered background
        images (resources/skins/{variant}/{tier}/podcast_{focus}_
        active.png), swapped here instead of toggling individual bg
        widgets, matching MusicLibraryScreen's own round 39/45 and
        RadioBrowserScreen's/BrowserScreen's own rounds 54/55. Header
        TEXT stays real, translatable normal/active widget pairs,
        toggled here too.
        """

        self._decodeBackgroundImage(self._focus)

        for column_name in COLUMNS:

            is_active = column_name == self._focus

            try:
                self[f"{column_name}_title_normal"].hide() if is_active else self[f"{column_name}_title_normal"].show()

                self[f"{column_name}_title_active"].show() if is_active else self[f"{column_name}_title_active"].hide()

            except Exception as error:

                logger.verbose(f"[Podcast] Unable to set column highlight visibility: {error}")

    # ------------------------------------------------------------------
    # Background image (device test round 56 -- mirrors
    # MusicLibraryScreen's own _decodeBackgroundImage()/
    # _onBackgroundImageDecoded() exactly, including the per-state
    # cache and stale-decode guard; see that file's own docstrings for
    # the full reasoning, not repeated here.)
    # ------------------------------------------------------------------

    def _decodeBackgroundImage(self, focus_state: str) -> None:

        if focus_state in self._background_pixmap_cache:

            if self["background"].instance is not None:

                self["background"].instance.setPixmap(self._background_pixmap_cache[focus_state])

                self["background"].show()

            return

        # Device test round 62 -- real bug found from a device log on
        # MainScreen (a slow decode, likely worsened by a concurrent
        # "gAccel alloc failed" the same log showed, left this
        # method's own cache check above still empty when another
        # call arrived before the first decode finished, causing a
        # second concurrent startDecode() on the same ePicLoad
        # instance -- confirmed directly as "startDecode() reported
        # failure" in the log). Same guard applied here defensively:
        # ePicLoad only supports one decode at a time per instance;
        # this simply skips starting a new one while one is already
        # running.
        if getattr(self, "_background_decode_in_progress", False):
            return

        if self["background"].instance is None:

            logger.verbose("[Podcast] background widget not ready yet, retrying decode shortly.")

            retry_timer = eTimer()

            retry_timer.callback.append(lambda: self._decodeBackgroundImage(focus_state))

            retry_timer.start(100, True)

            self._pending_background_retry_timer = retry_timer

            return

        image_path = resolve_skin_asset_path(
            self._skin_variant,
            _resolvePodcastResolutionTier(self._screen_width),
            f"podcast_{focus_state}_active.png",
        )

        self._pending_background_focus_state = focus_state

        try:
            width, height = self._screen_width, self._screen_height

            aspect = AVSwitch().getFramebufferScale()

            self._background_picload.setPara((width, height, aspect[0], aspect[1], False, 1, "#00000000"))

            self._background_decode_in_progress = True

            if self._background_picload.startDecode(image_path) != 0:
                raise RuntimeError("startDecode() reported failure")

        except Exception as error:

            self._background_decode_in_progress = False

            logger.verbose(f"[Podcast] Unable to decode background image {image_path}: {error}")

    # ------------------------------------------------------------------

    def _onBackgroundImageDecoded(self, picture_info=None) -> None:

        # Device test round 62 -- cleared in a finally below so every
        # branch (including early returns) reliably clears it once
        # the decode has genuinely finished.
        try:
            pixmap = self._background_picload.getData()

            if pixmap is None:
                return

            state = getattr(self, "_pending_background_focus_state", None)

            if state is not None:

                self._background_pixmap_cache[state] = pixmap

            if state != self._focus:
                return

            self["background"].instance.setPixmap(pixmap)

            self["background"].show()

        except Exception as error:

            logger.verbose(f"[Podcast] Unable to apply decoded background image: {error}")

        finally:

            self._background_decode_in_progress = False

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def focusPrevious(self) -> None:

        logger.verbose("[Podcast] LEFT pressed.")

        self._focus = COLUMNS[(COLUMNS.index(self._focus) - 1) % len(COLUMNS)]

        self._updateDisplay()

    # ------------------------------------------------------------------

    def focusNext(self) -> None:

        logger.verbose("[Podcast] RIGHT pressed.")

        self._focus = COLUMNS[(COLUMNS.index(self._focus) + 1) % len(COLUMNS)]

        self._updateDisplay()

    # ------------------------------------------------------------------

    def moveUp(self) -> None:

        self[f"{self._focus}_list"].up()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def moveDown(self) -> None:

        self[f"{self._focus}_list"].down()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def pageUp(self) -> None:

        widget = self[f"{self._focus}_list"]

        steps = min(PAGE_STEP, widget.getSelectedIndex())

        for _step in range(steps):

            widget.up()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def pageDown(self) -> None:

        widget = self[f"{self._focus}_list"]

        entries = widget.list or []

        steps = min(PAGE_STEP, max(0, len(entries) - 1 - widget.getSelectedIndex()))

        for _step in range(steps):

            widget.down()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def _onSelectionChanged(self) -> None:
        """
        PODCAST_SCREEN_SPEC.md "Available Podcasts"/"Subscribed
        Podcasts": "Selecting a podcast updates the Episodes column
        with the available episodes for that podcast." Only applies
        while browsing Available/Subscribed -- moving the selection
        within Episodes itself doesn't reload anything, but does
        restart the debounced codec check below (device test round
        29).
        """

        if self._focus == "episodes":

            self._hideEpisodeWarning()

            if config_manager.get("logging.log_station_codecs", True):

                self._episode_codec_timer.start(EPISODE_CODEC_DEBOUNCE_MS, True)

            # Device test round 57 -- fixes a real reported bug: moving
            # within an already-loaded Episodes list never refreshed
            # the info panel's own description, since only
            # _updateDisplay() called _updateInfoDescription() and
            # this method returned before reaching it. The first
            # episode's description showed correctly (set by the
            # _updateDisplay() call that ran when the episode list was
            # first loaded), but scrolling further never updated it.
            self._updateInfoDescription()

            return

        if self._focus not in ("available", "subscribed"):
            return

        podcast = self._selectedPodcast()

        if podcast is None:
            return

        self._loadEpisodes(podcast)

        # Device test round 57 -- same fix as above, for the Available/
        # Subscribed columns: show the newly selected podcast's own
        # description immediately rather than waiting for
        # _loadEpisodes()'s own eventual _updateDisplay() call (episode
        # fetching is asynchronous and may take a moment).
        self._updateInfoDescription()

    # ------------------------------------------------------------------

    def _selectedPodcast(self):

        source = self._available_podcasts if self._focus == "available" else self._subscribed_podcasts

        index = self[f"{self._focus}_list"].getSelectedIndex()

        if not (0 <= index < len(source)):
            return None

        return source[index]

    # ------------------------------------------------------------------

    def _hideEpisodeWarning(self) -> None:

        self["warning"].hide()

        self["status"].show()

    # ------------------------------------------------------------------

    def _checkSelectedEpisodeCodec(self) -> None:
        """
        Device test round 29 -- user request: "Sama voisi olla myos
        podcastien jaksoja selatessa," extending RadioBrowserScreen's
        own debounced ffprobe codec check (round 27/29) to podcast
        episodes. Gated by the same cfg.logging.log_station_codecs
        toggle (on by default) -- reused rather than adding a second,
        separate setting for what's conceptually the same feature.

        Unlike RadioBrowserScreen, this screen has no dedicated info-
        panel widget to update with a measured codec/bitrate line, so
        this only logs (still builds the same real-world data over
        time) and, on a failed/timed-out probe specifically, shows a
        brief warning via the existing "status" line -- the closest
        equivalent this screen's actual layout has to RadioBrowser-
        Screen's own info panel -- auto-reverting after
        EPISODE_CODEC_WARNING_MS via _episode_codec_revert_timer.
        """

        if not ffprobe_available():
            return

        index = self["episodes_list"].getSelectedIndex()

        if not self._episodes or not (0 <= index < len(self._episodes)):
            return

        episode = self._episodes[index]

        url = episode.get("playback_url")

        if not url:
            return

        title = episode.get("title", "?")

        # 1.5.000: ffprobe runs in a silent background thread
        def done(result, error):

            if error is None and result:

                logger.info(f"[Podcast] Episode codec (ffprobe): {title} -> {result}")

                return

            logger.info(f"[Podcast] Episode codec (ffprobe): {title} -> probe failed or timed out")

            if self._focus == "episodes" and self["episodes_list"].getSelectedIndex() == index:

                self["warning"].setText(_("Warning: this episode may not work."))

                self["warning"].show()

                self["status"].hide()

                self._episode_codec_revert_timer.start(EPISODE_CODEC_WARNING_MS, True)

        background_tasks.start("", lambda stop: ffprobe_probe(url), done, owner=self, key="podcast_codec")

    # ------------------------------------------------------------------

    def _loadEpisodes(self, podcast, force_refresh: bool = False) -> None:

        podcast_id = podcast.get("podcast_id")

        if not podcast_id:
            return

        self._current_podcast_id = podcast_id

        # Build 0010, device test round 23 -- kept alongside
        # _current_podcast_id so _addEpisodeToPlaylist() can store the
        # show's own name (playlist_manager.addTrack()'s artist=), not
        # just the episode's own title -- see that method's own
        # docstring.
        self._current_podcast_title = podcast.get("title", "")

        # 1.5.000: fetched in a background thread (the feed may be slow)
        self._episodes = []

        self._updateDisplay()

        def done(episodes, error):
            if error is None and self._current_podcast_id == podcast_id:
                self._episodes = episodes or []
                self._updateDisplay()

        background_tasks.start(
            _("Loading episodes..."),
            lambda stop: podcast_manager.getEpisodes(podcast_id, force_refresh=force_refresh),
            done,
            owner=self,
            key="podcast_episodes",
        )

    # ------------------------------------------------------------------
    # Search (PODCAST_SCREEN_SPEC.md "Search")
    # ------------------------------------------------------------------

    def searchPressed(self) -> None:

        logger.verbose("[Podcast] INFO pressed.")

        self.session.openWithCallback(
            self._searchQueryEntered,
            VirtualKeyBoard,
            title=_("Search podcasts"),
            text=self._search_query,
        )

    # ------------------------------------------------------------------

    def greenPressed(self) -> None:
        """
        Round 146, per direct request (colour-button audit): direct
        shortcut to whichever of the existing menu's own "Subscribe"
        (Available column) or "Add to playlist" (Episodes column)
        choices applies to the currently focused column -- no
        equivalent action exists for the Subscribed column itself
        (subscribing again to an already-subscribed podcast has no
        meaning), so this is a no-op there.
        """

        if self._focus == "available":

            podcast = self._selectedPodcast()

            if podcast is None or podcast_manager.isSubscribed(podcast.get("podcast_id")):

                return

            self._subscribeInBackground(podcast)

        elif self._focus == "episodes":

            index = self["episodes_list"].getSelectedIndex()

            if not (0 <= index < len(self._episodes)):

                return

            self._choosePlaylistForEpisode(self._episodes[index])

    # ------------------------------------------------------------------

    def redPressed(self) -> None:
        """
        Round 146, per direct request: direct shortcut to the
        Subscribed column's own existing "Unsubscribe" choice -- the
        inverse of greenPressed()'s own "Subscribe" above. A no-op in
        the Available/Episodes columns, which have no equivalent
        "remove" action of their own.
        """

        if self._focus != "subscribed":

            return

        podcast = self._selectedPodcast()

        if podcast is None:

            return

        podcast_manager.unsubscribe(podcast.get("podcast_id"))

        self._subscribed_podcasts = podcast_manager.getSubscriptions()

        self._updateDisplay()

    # ------------------------------------------------------------------

    def _searchQueryEntered(self, text) -> None:

        if text is None:
            return

        if not text.strip():
            return

        self._search_query = text

        self._popular_label = ""

        self["status"].setText(_("Searching..."))

        # Round 230: results follow the selected podcast language.
        language = self._podcastLanguage()

        # 1.5.000: the search runs in a background thread
        def done(raw_results, error):

            raw_results = raw_results or []


            results = podcast_manager.filterByLanguage(raw_results, language)

            # Round 235: counts to the log, as for Internet Radio.
            self._log(
                f"Search '{text}': API returned {len(raw_results)}, "
                f"{len(results)} kept (language filter '{language or 'all'}')."
            )

            self._available_podcasts = results

            self._focus = "available"

            self._rememberAvailableState()

            self._updateDisplay()

            if not results:

                self.session.open(
                    MessageBox,
                    _("No podcasts found for \"%s\".") % text,
                    MessageBox.TYPE_INFO,
                    timeout=4,
                )


        background_tasks.start(
            _("Searching podcasts..."),
            lambda stop: podcast_manager.searchPodcasts(text),
            done,
            owner=self,
            key="podcast_search",
        )

    # ------------------------------------------------------------------
    # Actions (PODCAST_SCREEN_SPEC.md "Podcast Actions")
    # ------------------------------------------------------------------

    _RSS_MESSAGES = {
        "invalid_url": "That is not a valid web address. It should start with http:// or https://.",
        "not_feed": "The address did not return an RSS podcast feed.",
        "network": "The feed could not be downloaded.",
        "no_episodes": "The feed has no playable episodes.",
        "save_failed": "The feed was read but saving the subscription failed.",
    }

    def _addRssFeedPressed(self) -> None:
        """1.4.009: add any RSS podcast feed by URL; the previous URL is shown for editing."""

        self.session.openWithCallback(
            self._rssUrlEntered,
            VirtualKeyBoard,
            title=_("RSS feed address (e.g. Yle Areena: https://feeds.yle.fi/areena/v1/series/1-50438875.rss)"),
            text=str(config_manager.get("podcast.last_rss_url", "https://") or "https://"),
        )

    # ------------------------------------------------------------------

    def _rssUrlEntered(self, text) -> None:

        if text is None:
            return

        url = text.strip()

        if not url or url == "https://":
            return

        try:
            config_manager.set("podcast.last_rss_url", url)
            config_manager.save()
        except Exception as error:
            self._log(f"Could not remember the RSS address: {error}")

        def done(result, error):

            podcast, reason = result if (result is not None and error is None) else (None, "network")

            if podcast is None:
                self.session.open(
                    MessageBox,
                    _(self._RSS_MESSAGES.get(reason, "The feed could not be added.")),
                    MessageBox.TYPE_ERROR,
                    timeout=8,
                )
                return

            self._subscribed_podcasts = podcast_manager.getSubscriptions()

            self._focus = "subscribed"

            self._updateDisplay()

            self.session.open(MessageBox, _("Added: {0}").format(podcast.get("title", url)), MessageBox.TYPE_INFO, timeout=4)

        background_tasks.start(
            _("Adding RSS feed..."),
            lambda stop: podcast_manager.addRssFeed(url),
            done,
            key="podcast_rss",
        )

    # ------------------------------------------------------------------

    def _subscribeInBackground(self, podcast) -> None:
        """1.5.000: subscribing fetches the feed, so it runs in a background thread."""

        def done(ok, error):
            if ok and error is None:
                self._subscribed_podcasts = podcast_manager.getSubscriptions()
                self._updateDisplay()
            else:
                self.session.open(MessageBox, _("Unable to subscribe."), MessageBox.TYPE_ERROR)

        background_tasks.start(
            _("Subscribing..."),
            lambda stop: podcast_manager.subscribe(podcast),
            done,
            key="podcast_subscribe",
        )

    # ------------------------------------------------------------------

    def _rememberAvailableState(self) -> None:
        """
        Round 235: stores the Available column's list for the next
        time this screen is opened (see _last_available_state).
        """

        _last_available_state["podcasts"] = list(self._available_podcasts)

        _last_available_state["query"] = self._search_query

        _last_available_state["popular_label"] = self._popular_label

        try:
            _last_available_state["index"] = self["available_list"].getSelectedIndex()

        except Exception:

            pass

    # ------------------------------------------------------------------

    def _podcastLanguage(self) -> str:
        """
        Round 230: effective podcast language code, "" meaning no
        filter. Stored setting: "" = follow the receiver's system
        language (default), "all" = no filter, otherwise a code.
        """

        stored = (config_manager.get("podcast.language", "") or "").strip().lower()

        if stored == "all":
            return ""

        return stored or getCurrentLanguage()

    # ------------------------------------------------------------------

    def _languageLabel(self, code: str) -> str:

        if not code:
            return _("All languages")

        return dict(PODCAST_LANGUAGE_CHOICES).get(code, code)

    # ------------------------------------------------------------------

    def bluePressed(self) -> None:

        logger.verbose("[Podcast] BLUE pressed.")

        stored = (config_manager.get("podcast.language", "") or "").strip().lower()

        system_code = getCurrentLanguage()

        def mark(code_value, text):

            return ("* " if stored == code_value else "") + text

        choices = [
            (mark("", "%s (%s)" % (_("System language"), self._languageLabel(system_code))), ""),
            (mark("all", _("All languages")), "all"),
        ]

        for code, name in PODCAST_LANGUAGE_CHOICES:

            choices.append((mark(code, name), code))

        self.session.openWithCallback(
            self._languageChosen,
            ChoiceBox,
            title=_("Language"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _languageChosen(self, choice) -> None:

        if choice is None:
            return

        config_manager.set("podcast.language", choice[1])

        config_manager.save()

        logger.verbose(f"[Podcast] Language set to {choice[1]!r} (effective {self._podcastLanguage()!r}).")

        # Re-fetch the popular list in the new language if that is
        # what the Available column is currently showing.
        if self._popular_label:

            self._fetchPopular()

        else:

            self._updateDisplay()

    # ------------------------------------------------------------------

    def _fetchPopular(self) -> None:

        language = self._podcastLanguage()

        self["status"].setText(_("Searching..."))

        def done(results, error):

            results = results or []

            self._search_query = ""

            self._available_podcasts = results

            self._popular_label = "%s: %s (%d)" % (_("Popular podcasts"), self._languageLabel(language), len(results))

            self._log(f"Popular podcasts: {len(results)} returned (language '{language or 'all'}').")

            self._focus = "available"

            self._rememberAvailableState()

            self._updateDisplay()

            if not results:

                self.session.open(
                    MessageBox,
                    _("No popular podcasts found."),
                    MessageBox.TYPE_INFO,
                    timeout=4,
                )


        background_tasks.start(
            _("Fetching popular podcasts..."),
            lambda stop: podcast_manager.getTrendingPodcasts(language),
            done,
            owner=self,
            key="podcast_popular",
        )

    # ------------------------------------------------------------------

    def okPressed(self) -> None:

        logger.verbose("[Podcast] OK pressed.")

        if self._focus == "available":

            self._availablePodcastMenu()

        elif self._focus == "subscribed":

            self._subscribedPodcastMenu()

        elif self._focus == "episodes":

            self._episodeMenu()

    # ------------------------------------------------------------------

    def yellowPressed(self) -> None:
        """
        Round 231, per direct request: YELLOW opens the same query OK
        opens in the Available column (Fetch popular / Search; plus
        the selected podcast's own Subscribe/Open there). From the
        other columns it offers just Fetch popular / Search.
        """

        logger.verbose("[Podcast] YELLOW pressed.")

        self._availablePodcastMenu(include_podcast=(self._focus == "available"))

    # ------------------------------------------------------------------

    def _availablePodcastMenu(self, include_podcast: bool = True) -> None:

        podcast = self._selectedPodcast() if include_podcast else None

        choices = []

        if podcast is not None:

            if podcast_manager.isSubscribed(podcast.get("podcast_id")):

                choices.append((_("Already subscribed"), "__noop__"))

            else:

                choices.append((_("Subscribe"), "subscribe"))

            choices.append((_("Open podcast"), "open"))

        # Round 230, per direct request ("OK-napille voisi laittaa
        # toiminnoksi Hae suosituimmat"): always offered, so OK is
        # useful even before anything has been searched.
        choices.append((_("Fetch popular podcasts"), "popular"))

        # Round 231, per direct request ("OK-napille voisi laittaa
        # toiseksi vaihtoehdoksi hae"): the text search that YELLOW
        # used to open directly.
        choices.append((_("Search"), "search"))
        choices.append((_("Add RSS feed"), "rss"))
        choices.append((_("Cancel"), "cancel"))

        self.session.openWithCallback(
            lambda choice: self._availableMenuChosen(choice, podcast),
            ChoiceBox,
            title=podcast.get("title", "?") if podcast is not None else _("Available"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _availableMenuChosen(self, choice, podcast) -> None:

        if choice is None or choice[1] in ("cancel", "__noop__"):
            return

        if choice[1] == "popular":

            self._fetchPopular()

            return

        if choice[1] == "search":

            self.searchPressed()

            return

        if choice[1] == "rss":

            self._addRssFeedPressed()

            return

        if choice[1] == "subscribe":

            self._subscribeInBackground(podcast)

        elif choice[1] == "open":

            self._loadEpisodes(podcast)

            self._focus = "episodes"

            self._updateDisplay()

    # ------------------------------------------------------------------

    def _subscribedPodcastMenu(self) -> None:

        podcast = self._selectedPodcast()

        if podcast is None:

            # nothing subscribed yet: OK still offers adding an RSS feed
            self._addRssFeedPressed()

            return

        choices = [
            (_("Open podcast"), "open"),
            (_("Refresh"), "refresh"),
            (_("Add RSS feed"), "rss"),
            (_("Unsubscribe"), "unsubscribe"),
            (_("Cancel"), "cancel"),
        ]

        self.session.openWithCallback(
            lambda choice: self._subscribedMenuChosen(choice, podcast),
            ChoiceBox,
            title=podcast.get("title", "?"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _subscribedMenuChosen(self, choice, podcast) -> None:

        if choice is None or choice[1] == "cancel":
            return

        podcast_id = podcast.get("podcast_id")

        if choice[1] == "rss":

            self._addRssFeedPressed()

            return

        if choice[1] == "open":

            self._loadEpisodes(podcast)

            self._focus = "episodes"

            self._updateDisplay()

        elif choice[1] == "refresh":

            self["status"].setText(_("Refreshing..."))

            def done(ok, error):

                if not ok or error is not None:

                    self.session.open(
                        MessageBox,
                        _("Refresh failed -- keeping previous information."),
                        MessageBox.TYPE_INFO,
                        timeout=4,
                    )

                self._subscribed_podcasts = podcast_manager.getSubscriptions()

                if self._current_podcast_id == podcast_id:

                    self._episodes = podcast_manager.getEpisodes(podcast_id)

                self._updateDisplay()

            background_tasks.start(
                _("Refreshing podcast..."),
                lambda stop: podcast_manager.refreshPodcast(podcast_id),
                done,
                owner=self,
                key="podcast_refresh",
            )

        elif choice[1] == "unsubscribe":

            podcast_manager.unsubscribe(podcast_id)

            self._subscribed_podcasts = podcast_manager.getSubscriptions()

            self._updateDisplay()

    # ------------------------------------------------------------------

    def _episodeMenu(self) -> None:

        index = self["episodes_list"].getSelectedIndex()

        if not (0 <= index < len(self._episodes)):
            return

        episode = self._episodes[index]

        choices = [
            (_("Play"), "play"),
            (_("Add to playlist"), "add_to_playlist"),
            # Round 241, per direct request: download the episode.
            (_("Record episode"), "record"),
            (_("Cancel"), "cancel"),
        ]

        self.session.openWithCallback(
            lambda choice: self._episodeMenuChosen(choice, episode),
            ChoiceBox,
            title=episode.get("title", "?"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _episodeMenuChosen(self, choice, episode) -> None:

        if choice is None or choice[1] == "cancel":
            return

        if choice[1] == "play":

            self._playEpisode(episode)

        elif choice[1] == "add_to_playlist":

            self._choosePlaylistForEpisode(episode)

        elif choice[1] == "record":

            self._recordEpisode(episode)

    # ------------------------------------------------------------------

    def _onDownloadTick(self) -> None:
        """Once a second: download progress on the top line."""

        status = recording_manager.getDownloadStatus()

        if status["active"]:

            percent = status["percent"]

            amount = f"{percent}%" if percent >= 0 else f"{status['bytes'] // (1024 * 1024)} MB"

            self["status"].setText(_("Downloading: {0} - {1}").format(amount, status["title"]))

            self._download_status_shown = True

        elif self._download_status_shown:

            self._download_status_shown = False

            self._refreshStatusLine()

    # ------------------------------------------------------------------

    def _recordEpisode(self, episode) -> None:
        """
        Round 241: downloads the whole episode in the background into
        "<recording folder>/Podcast/<podcast>_<episode>.<ext>"
        (RecordingManager); MainScreen reports the result and the file
        is added to the "Recordings (Podcast)" playlist.
        """

        playback_url = episode.get("playback_url")

        if not playback_url:

            self.session.open(MessageBox, _("This episode has no playable audio."), MessageBox.TYPE_ERROR)

            return

        title = episode.get("title", "") or _("Podcast")

        ok, result = recording_manager.startPodcastDownload(
            self._current_podcast_title or "",
            title,
            playback_url,
            podcast_manager.withDate(episode.get("published"), episode.get("description", "")),
        )

        if ok:

            self._log(f"Episode download started: {title} -> {result}")

            self._onDownloadTick()

            self.session.open(
                MessageBox,
                _("Downloading episode: {0}").format(title),
                MessageBox.TYPE_INFO,
                timeout=3,
            )

            return

        self._log(f"Episode download not started: {result}")

        messages = {
            "no_folder": "No recording folder available. Set one in Settings, or connect a disk/USB.",
            "no_space": "Not enough free disk space for recording.",
            "already": "A podcast download is already in progress.",
            "no_url": "This episode has no playable audio.",
        }

        self.session.open(
            MessageBox,
            _(messages.get(result, "Recording could not be started.")),
            MessageBox.TYPE_ERROR,
            timeout=6,
        )

    # ------------------------------------------------------------------
    # Playback (PODCAST_SCREEN_SPEC.md "Playback Integration")
    # ------------------------------------------------------------------

    def _playEpisode(self, episode) -> None:
        """
        Episodes are finite, seekable audio files (unlike a live
        Internet Radio stream), so this uses the same playQueue()
        local-file-style playback path as BrowserScreen/PlaylistScreen
        rather than playStream() -- see PLAYBACK_CONTROLLER_SPEC.md's
        own confirmation that Enigma2's GStreamer/MP3 service factory
        already resolves http(s):// URIs the same way it resolves
        local paths, so no podcast-specific playback path is needed
        here either.
        """

        if self._playback is None:
            return

        playback_url = episode.get("playback_url")

        if not playback_url:

            self.session.open(MessageBox, _("This episode has no playable audio."), MessageBox.TYPE_ERROR)

            return

        self._log(f"Playback requested: {episode.get('title', '?')}")

        # Round 231: remember the description so MainScreen can show it.
        podcast_manager.rememberEpisode(
            playback_url,
            episode.get("title", ""),
            self._current_podcast_title,
            podcast_manager.withDate(episode.get("published"), episode.get("description", "")),
        )

        if self._playback.playQueue([playback_url], start_index=0):

            self._rememberAvailableState()

            self.close("played")

        else:

            self.session.open(MessageBox, _("Playback failed"), MessageBox.TYPE_ERROR)

    # ------------------------------------------------------------------
    # Playlist integration (PODCAST_SCREEN_SPEC.md "Playlist
    # Integration")
    # ------------------------------------------------------------------

    def _choosePlaylistForEpisode(self, episode) -> None:

        names = playlist_manager.getPlaylistNames()

        choices = [(name, name) for name in names]

        choices.append((_("Create New"), "__new__"))
        choices.append((_("Cancel"), "__cancel__"))

        self.session.openWithCallback(
            lambda choice: self._playlistChosenForEpisode(choice, episode),
            ChoiceBox,
            title=_("Select playlist"),
            list=choices,
        )

    # ------------------------------------------------------------------

    def _playlistChosenForEpisode(self, choice, episode) -> None:

        if choice is None or choice[1] == "__cancel__":
            return

        if choice[1] == "__new__":

            self.session.openWithCallback(
                lambda name: self._createPlaylistForEpisode(name, episode),
                VirtualKeyBoard,
                title=_("New playlist name"),
                text="",
            )

            return

        self._addEpisodeToPlaylist(choice[1], episode)

    # ------------------------------------------------------------------

    def _createPlaylistForEpisode(self, name, episode) -> None:

        if not name:
            return

        self._addEpisodeToPlaylist(name, episode)

    # ------------------------------------------------------------------

    def _addEpisodeToPlaylist(self, playlist_name, episode) -> None:

        playback_url = episode.get("playback_url")

        if not playback_url:

            self.session.open(MessageBox, _("This episode has no playable audio."), MessageBox.TYPE_ERROR)

            return

        # Build 0010, device test round 1: per user request ("Siina
        # voisi tulla perana (podcast), kuten radion suosikkilistoilla"),
        # mirrors PlaylistScreen's own "(Radio)" suffix convention for
        # its combined playlist/radio-list display. Also fixes a real
        # bug found in the same round: without an explicit title,
        # addTrack() derived one from the URL via os.path.basename(),
        # which for a URL with query-string parameters (confirmed from
        # a real device log -- Bauer's own podcast CDN does this)
        # included the entire query string verbatim in the stored
        # title. The episode's own real title is already known here,
        # so there's no reason to derive a worse one from the URL.
        episode_title = episode.get("title", "?")

        # Round 231: remember the description so MainScreen can show it.
        podcast_manager.rememberEpisode(
            playback_url,
            episode_title,
            self._current_podcast_title,
            podcast_manager.withDate(episode.get("published"), episode.get("description", "")),
        )

        display_title = f"{episode_title} ({_('Podcast')})"

        if playlist_manager.addTrack(playlist_name, playback_url, title=display_title, artist=self._current_podcast_title):

            self.session.open(
                MessageBox,
                _("Added to playlist: %s") % playlist_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            self.session.open(MessageBox, _("Unable to add to playlist."), MessageBox.TYPE_ERROR)

    # ------------------------------------------------------------------
    # Event Handlers
    # ------------------------------------------------------------------

    def infoPressed(self) -> None:

        logger.verbose("[Podcast] INFO pressed.")

        title, content = guide_manager.getGuide("podcastscreen")

        self.session.open(GuideScreen, title, content)

    # ------------------------------------------------------------------

    def menuPressed(self) -> None:
        """
        Round 190, per direct request (Main Menu removed entirely --
        see mainscreen.py's own round 190 comment on menuPressed()):
        opens SettingsScreen directly instead of Main Menu, then
        simply returns here on close. Imported locally, not at module
        level, to avoid any future circular import with
        settingsscreen.py (see browserscreen.py's own round 190
        comment for a concrete example of this actually happening).
        """

        logger.verbose("[Podcast] MENU pressed.")

        from .settingsscreen import SettingsScreen

        self.session.open(SettingsScreen)

    # ------------------------------------------------------------------

    def exitPressed(self) -> None:

        logger.verbose("[Podcast] EXIT pressed.")

        self._log("Closing")

        self._rememberAvailableState()

        self.close(None)

    # ------------------------------------------------------------------

    def __repr__(self) -> str:

        return f"PodcastScreen(initialized={self._initialized})"


# ==============================================================================
# End of file
# ==============================================================================
