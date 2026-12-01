# ==============================================================================
#
# MediaPlayer3
#
# File        : settingsscreen.py
#
# Description :
#
#     SettingsScreen
#
#     User configurable settings. Never performs playback, directory
#     browsing or Enigma2 service control -- it talks only to
#     ConfigurationManager (config.py) and Logger.
#
# Implements :
#
#     SETTINGSSCREEN_SPEC.md v0.1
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
# 2026-07-14  Build 0005
#   - "Automatically play next track" is now a real, active setting
#     (previously listed as "(future)").
#   - Added User Interface category: Show progress bar / elapsed time /
#     remaining time / playback state -- MainScreen presentation
#     toggles (SETTINGSSCREEN_SPEC.md section 6).
#   - _wasDeveloperModeVisible() no longer hardcodes the base entry
#     count, so future entries don't silently break Developer Mode's
#     show/hide rebuild logic.
#
# 2026-07-19  Build 0006
#   - Added Language, Skin and Theme entries (SKIN_MANAGER_SPEC.md /
#     LOCALIZATION_MANAGER_SPEC.md). Changes apply immediately to
#     LocalizationManager/SkinManager -- newly-opened Screens (e.g.
#     Main Menu) reflect the change right away since they read
#     colors/translations at their own open time; MainScreen's own
#     already-built skin (fixed once per Screen.__init__ by Enigma2)
#     picks up the change on its next creation (app restart), not
#     while it stays open -- this is a real Enigma2 Screen/skin
#     limitation, not something SettingsScreen can work around from
#     outside MainScreen (see docs/Claude_notes_build0006.txt).
#
# 2026-07-19  Build 0006 (device test round 1)
#   - Added "Custom background color" entry, shown only when Theme is
#     set to "custom" -- requested after a real device test.
#   - Visibility bookkeeping (which conditional entries are shown)
#     replaced with an explicit (developer_mode, is_custom_theme)
#     tuple comparison instead of a fragile "list length changed"
#     check, now that there are two independent conditional entries
#     instead of one.
#
# 2026-07-19  Build 0006 (device test round 3)
#   - Startup directory is now picked via LocationBox (a directory
#     browser), instead of typed as plain text -- requested after a
#     real device test.
#   - Added "Seek step (seconds)" entry (playback.seek_step_seconds).
#
# 2026-07-19  Build 0006 (device test round 4)
#   - Directory browser now shows a clear on-screen instruction
#     ("Browse to the desired directory, then press GREEN...")
#     confirming how to confirm a selection, per user feedback that
#     GREEN worked but wasn't documented on screen.
#
# 2026-07-19  Build 0007
#   - Added Radio default country/language, navigation mode, history
#     size entries. Added YELLOW: "Clear radio history"
#     (BUILD_0007_PLAN.md "History may be cleared from Settings.") --
#     a deliberate, limited use of a colour button for a genuinely
#     occasional, optional action, per user guidance.
#
# 2026-07-24  Build 0007 (device test round 3)
#   - Added "Resume radio station on start" (radio.resume_on_start).
#
# 2026-07-24  Build 0007 (device test round 5)
#   - Added INFO handling: SettingsScreen previously had no
#     "InfoActions" context at all, showing Enigma2's "unhandled key"
#     indicator (same audit that found PlaylistScreen missing it,
#     confirmed on OpenATV). Shows the currently selected entry's name
#     and value.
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
#   - Fullscreen skin (position=0,0, scaled from a design canvas,
#     theme background colour), matching MainScreen's own approach
#     since Build 0005 -- requested so the box's own background never
#     shows through and the theme's background colour (e.g. the new
#     Gray theme, #A0A0A0) fills the whole display consistently.
#
# 2026-07-26  Build 0007 (device test round 9)
#   - Fixed a real bug confirmed by device screenshots: every text
#     Label widget showed a solid black backdrop instead of the
#     theme's background colour (visible as black boxes around all
#     text against the new Gray theme's #A0A0A0 background) -- and,
#     per the user, would show the box's own live video/background
#     bleeding through instead of solid colour if TV were playing
#     underneath. Root cause: Enigma2 Label widgets paint an opaque
#     backdrop by default (the exact issue MainScreen itself hit and
#     fixed back in Build 0005 -- see this file's own July 2026
#     Build 0005 entry) -- MainScreen's widgets already had
#     transparent="1" + foregroundColor set, but this screen's own
#     Build 0007 round 8 fullscreen conversion never added it. Added
#     transparent="1" and foregroundColor="{text_color}" to every
#     Label-type widget, matching MainScreen's own working pattern.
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
#   - Round 11's 8-digit opaque-alpha fix still didn't stop the box's
#     own video/background showing through behind text (confirmed by
#     a further device screenshot). The user found, empirically, that
#     a WHITE background reliably avoids the issue where gray/near-
#     black backgrounds don't (visible directly in the screenshot:
#     Main Menu's first rows render on a solid opaque white bar while
#     the rest of the list shows the background through). Every text-
#     bearing widget (Label AND List types) now uses a fixed white
#     background + near-black text (skin.PANEL_BACKGROUND_COLOR /
#     PANEL_TEXT_COLOR) instead of the active theme's own background/
#     text colours -- the outer screen background (edges) still uses
#     the theme colour ("Reunat saavat jäädä harmaiksi").
#
# 2026-07-28  Build 0008
#   - Added HELP key handling: opens HelpScreen with this screen's own
#     context-sensitive help document via HelpManager.getHelp(). HELP
#     key action names are PROVISIONAL/unverified on real hardware --
#     see compatibility.py's HELP_KEY_ACTIONS.
#
# 2026-07-29  Build 0008 (device test round 1)
#   - Added "Music Library directory" (cfg.library.scan_directory),
#     using the exact same LocationBox directory browser as Startup
#     directory -- requested after real device testing ("Asetuksissa
#     voisi olla music library kansion valinta samalla tavalla kuin on
#     browserilla"). Generalized _openDirectoryPicker()/
#     _directoryPicked() to work with either directory setting instead
#     of only Startup directory.
# ------------------------------------------------------------------------------

from __future__ import annotations

import os

from enigma import ePicLoad, eTimer

from Components.ActionMap import ActionMap, HelpableActionMap
from Components.AVSwitch import AVSwitch
from Components.config import ConfigSelection, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Sources.StaticText import StaticText
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

from .browserscreen import BrowserScreen
from .compatibility import compatibility
from .guide_manager import guide_manager
from .guide_screen import GuideScreen
from .config import cfg, config_manager
from .internetradio_manager import internetradio_manager
from . import background_tasks
from . import equalizer
from .localization import _
from .logger import logger
from .paths import BUTTON_ICON_PATH
from .radiobrowserscreen import RadioBrowserScreen
from .skin import resolve_skin_asset_path, skin_manager, to_opaque_skin_color

# Device test round 59 -- background-image variant/tier system, a
# copy of MusicLibraryScreen's own (round 39/46). Simpler than every
# other converted screen: SettingsScreen has a single always-focused
# list (no multiple panels to switch between), so there's only ONE
# background image per variant/tier -- no per-state swapping, no
# normal/active header pair, the header is always shown in its own
# "active" colour.
SETTINGS_SKIN_VARIANTS = ("light", "dark", "test_skin", "vintage_radio", "jukebox")

SETTINGS_DEFAULT_SKIN_VARIANT = "light"

SETTINGS_SKIN_PALETTES = {
    "light": {
        "panel_background_color": "#F9F9F9",
        "list_background_color": "#EAEAEA",
        "panel_text_color": "#1A1A1A",
        "header_fg": "#036DFA",
        "hint_fg": "#036DFA",
        "info_label_fg": "#036DFA",
        "selected_row_bg": "#A491FB",
        "selected_row_fg": "#1A1A1A",
    },
    "dark": {
        "panel_background_color": "#1C202B",
        "list_background_color": "#161922",
        "panel_text_color": "#F0F0F0",
        "header_fg": "#FFFFFF",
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
# round 149 comment for the full reasoning. This screen's own single
# header_fg (no active/inactive distinction) uses the brighter of
# MainScreen's own two header tones.
SETTINGS_SKIN_PALETTES["test_skin"] = {
    "panel_background_color": "#1C1610",
    "list_background_color": "#161108",
    "panel_text_color": "#E8A24C",
    "header_fg": "#FFC978",
    "hint_fg": "#FFC978",
    "info_label_fg": "#FFC978",
    "selected_row_bg": "#C08A45",
    "selected_row_fg": "#1A1206",
}

# Round 155, per direct request: independent copy, see mainscreen.py's
# own round 155 comment for the full reasoning.
SETTINGS_SKIN_PALETTES["vintage_radio"] = {
    "panel_background_color": "#1C1610",
    "list_background_color": "#161108",
    "panel_text_color": "#E8A24C",
    "header_fg": "#FFC978",
    "hint_fg": "#FFC978",
    "info_label_fg": "#FFC978",
    "selected_row_bg": "#C08A45",
    "selected_row_fg": "#1A1206",
}

# 1.5.009: Jukebox palette: cream panels in the chrome/neon frame, dark brown text, neon-blue active
# tab text, blue hints -- the same look as the main screen (the pictures are resources/skins/jukebox).
SETTINGS_SKIN_PALETTES["jukebox"] = {
    "panel_background_color": "#ECC58E",
    "list_background_color": "#DDB377",
    "panel_text_color": "#1A1208",
    "header_fg": "#4FB4FF",
    "hint_fg": "#0B4BB5",
    "info_label_fg": "#0B4BB5",
    "selected_row_bg": "#4C270E",
    "selected_row_fg": "#FFE3B0",
}


def _resolveSettingsSkinVariant() -> str:

    variant = config_manager.get("appearance.skin", SETTINGS_DEFAULT_SKIN_VARIANT)

    if variant not in SETTINGS_SKIN_VARIANTS:
        return SETTINGS_DEFAULT_SKIN_VARIANT

    return variant


def _resolveSettingsResolutionTier(screen_width: int) -> str:

    return "hd" if screen_width >= 1000 else "sd"


class SettingsScreen(Screen, ConfigListScreen, HelpableScreen):
    """
    User configuration screen.

    Settings are grouped into the categories defined in
    SETTINGSSCREEN_SPEC.md section 4: General, Playback, Logging,
    Developer. "Restore TV service on Exit" is only shown once
    Developer Mode is enabled, and is not part of normal Settings
    (SETTINGSSCREEN_SPEC.md section 5).
    """

    SPECIFICATION_VERSION = "0.7"
    ARCHITECTURE_VERSION = "0.3"

    # Device test round 59 -- changed from 600x465 to 1672x941,
    # matching MusicLibraryScreen's own round 39 reasoning.
    DESIGN_WIDTH = 1672
    DESIGN_HEIGHT = 941

    # ------------------------------------------------------------------

    def _buildSkin(self, width: int, height: int) -> str:
        """
        Device test round 59 -- reuses MusicLibraryScreen's own
        background-image approach (per direct request), simplified
        for a single always-focused list: one header (a gear icon,
        always shown "active"), one wide config list, an info area
        showing the currently selected setting's own help text (new
        this round), and a 5-item hint row (including a fixed-colour
        YELLOW remote-button icon, unrecoloured unlike every other
        hint icon -- see the background image generation script's own
        comment for why).
        """

        sx = width / SettingsScreen.DESIGN_WIDTH
        sy = height / SettingsScreen.DESIGN_HEIGHT

        self._screen_width = width

        self._screen_height = height

        self._skin_variant = _resolveSettingsSkinVariant()

        palette = SETTINGS_SKIN_PALETTES[self._skin_variant]

        panel_background_color = to_opaque_skin_color(palette["panel_background_color"])
        panel_text_color = palette["panel_text_color"]

        # Round 151, per direct request: see browserscreen.py's own
        # round 151 comment for the full reasoning. No scrollbar issue
        # here (this screen's own config list doesn't define a
        # hardcoded scrollbarBackgroundColor at all), so only the info
        # widget's own background needs the same treatment.
        info_background_attr = (
            'transparent="1"' if self._skin_variant in ("test_skin", "vintage_radio", "jukebox") else f'backgroundColor="{panel_background_color}"'
        )

        def rect(x, y, w, h):
            return f'position="{int(x * sx)},{int(y * sy)}" size="{int(w * sx)},{int(h * sy)}"'

        def font(size):
            return f'font="Bold;{max(10, int(size * sx))}"'

        # Round 194, per direct request ("Asetuksissa ei ole vielä
        # 2-rivistä buttonbar-aluetta, se voidaan vielä lisätä"): this
        # screen's own existing single-row hint text (OK: Edit /
        # LEFT/RIGHT: Change / YELLOW: Clear Radio History / MENU: Save
        # / EXIT: Save & Back -- see __init__'s own self["hint_text_*"]
        # assignments, unchanged by this branch) is repositioned into
        # the SAME two-row layout the other five screens got in round
        # 192: a text row at y=846 followed by a colour-button/icon row
        # at y=881, mirroring browserscreen.py's own system_skin branch
        # almost exactly (same buttonTemplatePanel()/bundledIcon()
        # helpers, same bundled 35x25 icon files, same right-anchored
        # OK/MENU/INFO/HELP/EXIT icon cluster). Unlike those five
        # screens, this one keeps its own existing widget names
        # (hint_text_ok/leftright/yellow/menu/exit) rather than the
        # generic ok/menu/info/help/exit names, since __init__ already
        # supplies exactly these five Label sources and no others --
        # inventing new hint_text_info/hint_text_help widgets here
        # would need new Python-side registrations for text this screen
        # has never shown. Only YELLOW (clearRadioHistoryPressed) is a
        # genuinely-bound colour action on this screen, so it's the
        # only buttonTemplatePanel() rendered, positioned under its own
        # text column exactly like every other screen's single
        # genuinely-bound colour does.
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
            x_ok, x_leftright, x_yellow, x_menu = column_x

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
                    font="Bold;{max(10, int(17 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_leftright"
                    {rect(x_leftright, 846, 300, 35)}
                    font="Bold;{max(10, int(17 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_yellow"
                    {rect(x_yellow, 846, 300, 35)}
                    font="Bold;{max(10, int(17 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(x_menu, 846, 190, 35)}
                    font="Bold;{max(10, int(17 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(x_exit, 846, 190, 35)}
                    font="Bold;{max(10, int(17 * sx))}"
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>
            """ if show_hint_text else ""

            hint_bar_xml = f"""
            {hint_text_row_xml}

            {buttonTemplatePanel("yellow", x_yellow, 881)}

            {buttonTemplatePanel("blue", x_menu, 881, 260)}

            {bundledIcon("ok", x_icon_ok, 881)}

            {bundledIcon("menu", x_icon_menu, 881)}

            {bundledIcon("info", x_icon_info, 881)}

            {bundledIcon("help", x_icon_help, 881)}

            {bundledIcon("exit", x_icon_exit, 881)}
            """

        else:

            hint_bar_xml = f"""
            <widget name="hint_text_ok"
                    {rect(72, 874, 140, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_leftright"
                    {rect(220, 874, 255, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_yellow"
                    {rect(485, 874, 310, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_blue"
                    {rect(795, 874, 190, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(999, 874, 171, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(1216, 874, 296, 63)}
                    font="Bold;{max(10, int(21 * sx))}"
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>
            """

        return f"""
        <screen name="MediaPlayer3SettingsScreen"
                position="0,0"
                size="{width},{height}"
                backgroundColor="{panel_background_color}"
                title="MediaPlayer3 - Settings">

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

            <widget name="header_title"
                    {rect(88, 80, 1500, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_fg']}"
                    transparent="1"/>

            <widget name="config"
                    {rect(40, 138, 1590, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarMode="showOnDemand"/>

            <widget name="info"
                    {rect(60, 702, 1550, 130)}
                    {font(26)}
                    halign="center"
                    valign="center"
                    foregroundColor="{palette['info_label_fg']}"
                    {info_background_attr}/>

            {hint_bar_xml}

        </screen>
        """

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def __init__(self, session):

        width, height = compatibility.getDesktopSize(self.DESIGN_WIDTH, self.DESIGN_HEIGHT)

        self.skin = self._buildSkin(width, height)

        Screen.__init__(self, session)

        HelpableScreen.__init__(self)

        self.session = session

        self._directory_picker_target = None

        self._initialized = False

        self._log("Created")

        self._log("Initializing")

        self._log("Configuration loaded.")

        self.list = []

        # Device test round 63 -- moved to BEFORE ConfigListScreen.
        # __init__() below, which creates "config" internally: this
        # project's own Round 7 paint-order rule (earlier self[name]=
        # ... insertion paints underneath) means "background" must be
        # inserted first. It was backwards here -- ConfigListScreen.
        # __init__() ran first, so "config" was inserted before
        # "background", and the background image painted ON TOP of
        # the list once decoded. Confirmed directly: disabling the
        # background entirely (round 62's own diagnostic) fixed the
        # list's own text rendering completely, and the user's own
        # description ("kuva latautui tekstin päälle ja kuulsi vähän
        # läpi") matches this exactly.
        self["background"] = Pixmap()

        self._background_picload = ePicLoad()

        compatibility.connectPictureDataSignal(self._background_picload, self._onBackgroundImageDecoded)

        ConfigListScreen.__init__(self, self.list, session=session)

        self["header_title"] = background_tasks.makeHeaderLabel(_("Settings"))

        background_tasks.watchHeader(self, "header_title")

        # Device test round 59 -- new: shows the currently selected
        # setting's own short help text, per direct request
        # ("Info-ikkunassa voisi olla asetuskohtainen ohje"). Didn't
        # exist before this round.
        self["info"] = Label("")

        self["hint_text_ok"] = Label(_("OK: Edit"))
        self["hint_text_leftright"] = Label(_("LEFT/RIGHT: Change"))
        self["hint_text_yellow"] = Label(_("YELLOW: Clear Radio History"))
        self["hint_text_blue"] = Label(_("BLUE: Equalizer"))
        # Round 190: "MENU: Save" -- MENU no longer navigates anywhere
        # (Main Menu is gone, and "open settings" from Settings itself
        # is a no-op -- see menuPressed()'s own round 190 comment), it
        # only saves the current configuration now, same as EXIT does
        # on its way back.
        self["hint_text_menu"] = Label(_("MENU: Save"))
        self["hint_text_exit"] = Label(_("EXIT: Save & Back"))

        # Round 194: system_skin's own two-row hint bar needs a
        # source for its one genuinely-bound colour button (YELLOW --
        # see buttonTemplatePanel()'s own "key_{color_name}" source
        # reference in _buildSkin()), plus a Pixmap for each of the
        # bundled OK/MENU/INFO/HELP/EXIT icons its own <widget
        # name="hint_icon_X"> declares -- both per the same
        # skin.SkinError precedent documented in the other five
        # screens' own round 192 comments: a skin defining a widget
        # Python never created fails outright.
        self["key_yellow"] = StaticText(_("Clear Radio History"))
        self["key_blue"] = StaticText(_("Equalizer"))

        self["hint_icon_ok"] = Pixmap()
        self["hint_icon_menu"] = Pixmap()
        self["hint_icon_info"] = Pixmap()
        self["hint_icon_help"] = Pixmap()
        self["hint_icon_exit"] = Pixmap()

        actions = {
            "ok": self.keyOK,
            "cancel": self.exitPressed,
            "left": self.keyLeft,
            "right": self.keyRight,
            "menu": self.menuPressed,
            "yellow": self.clearRadioHistoryPressed,
            "blue": self.equalizerPressed,
        }

        # Round 132, per direct request: EPG/INFO used to show the
        # highlighted setting's own description, already visible
        # directly in this screen; now opens this screen's own help
        # content instead, matching every other screen.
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

        contexts = ["SetupActions", "MenuActions", "ColorActions", "InfoActions", "InfobarEPGActions", "HelpActions"]

        help_text_by_handler = {
            self.keyOK: _("edit the highlighted setting"),
            self.exitPressed: _("save and exit"),
            self.keyLeft: _("change the highlighted setting"),
            self.keyRight: _("change the highlighted setting"),
            self.menuPressed: _("save the current configuration"),
            self.clearRadioHistoryPressed: _("clear radio history"),
            self.infoPressed: _("show information about this screen"),
        }

        try:

            helpable_actions = {
                action_name: (handler, help_text_by_handler.get(handler, ""))
                for action_name, handler in actions.items()
            }

            self["actions"] = HelpableActionMap(self, contexts, helpable_actions, -1)

        except Exception as error:

            logger.warning(f"[SettingsScreen] HelpableActionMap unavailable, falling back to plain ActionMap: {error}")

            self["actions"] = ActionMap(contexts, actions, -1)

        # 1.5.000: a list row that only reacts to OK ("Restore default settings")
        self._restore_element = ConfigSelection(choices=[("run", _("Press OK"))], default="run")

        # 1.6.000: "Equalizer settings" opens the band editor; _eq_was_enabled detects the switch-on
        self._eq_open_element = ConfigSelection(choices=[("run", _("Press OK"))], default="run")

        self._eq_was_enabled = bool(cfg.equalizer.enabled.value)

        self._buildList()

        # Device test round 62's own diagnostic (temporarily disabling
        # this call) confirmed the background image was the cause of
        # the reported "list flashes then fades" symptom -- round 63
        # found and fixed the real root cause (a widget insertion-
        # order bug: "background" was being created AFTER
        # ConfigListScreen.__init__() had already created "config"
        # internally, so the background painted on top of the list
        # once decoded, instead of underneath it). Re-enabled now that
        # the actual fix is in place.
        self._decodeBackgroundImage()

        self._updateSettingInfo()

        # Round 103, per direct request (info text reportedly still
        # not visible on open, even after investigating the code
        # itself last round and finding nothing wrong with it): the
        # __init__-time call above runs before Enigma2 has actually
        # attached this screen's own widgets to the screen ("config"
        # widget's own getCurrent() isn't reliable yet at this point
        # in the lifecycle) -- same class of timing issue MainScreen's
        # own onShown.append(self._onShown) already exists to handle.
        # Re-running it once the screen is actually shown covers the
        # case where the __init__-time call silently got nothing
        # useful back.
        self.onShown.append(self._updateSettingInfo)

        self._initialized = True

        self._log("Ready")

    # ------------------------------------------------------------------

    def _log(self, message: str) -> None:

        logger.info("[SettingsScreen] %s", message)

    # ------------------------------------------------------------------

# End of Part 1
    # ------------------------------------------------------------------
    # Configuration Entries (SETTINGSSCREEN_SPEC.md sections 4-6)
    # ------------------------------------------------------------------

    def _buildList(self) -> None:
        """
        (Re)build the visible configuration entry list.

        Rebuilt whenever the custom theme selection is toggled, since
        "Custom background color" (Build 0006) is only shown under
        its own condition. Device test round 31: "Disable Restore TV
        service on Exit" / "Developer Mode" no longer exist as
        separate concepts (Developer Mode now derives directly from
        Logging Level -- see config_manager.isDeveloperMode()), so
        rebuilding no longer needs to react to either.
        """

        entries = [
            getConfigListEntry(_("Startup directory"), cfg.general.startup_directory),
            getConfigListEntry(_("Music Library directory"), cfg.library.scan_directory),
            getConfigListEntry(_("Hidden files"), cfg.general.hidden_files),
            getConfigListEntry(_("Show in main menu (restart required)"), cfg.general.show_in_main_menu),
            getConfigListEntry(_("Skin"), cfg.appearance.skin),
            getConfigListEntry(_("Show upper hint row"), cfg.ui.show_hint_text_row),
        ]

        entries += [
            getConfigListEntry(_("Return to start of playlist"), cfg.playback.loop_playlist),
            getConfigListEntry(_("Automatically play next track"), cfg.playback.auto_play_next),
            getConfigListEntry(_("Seek step (seconds)"), cfg.playback.seek_step_seconds),
            getConfigListEntry(_("Lyrics offset step (seconds)"), cfg.playback.lyrics_offset_step_seconds),
            getConfigListEntry(_("Use ffprobe for codec info"), cfg.playback.enable_ffprobe),
            getConfigListEntry(_("Equalizer"), cfg.equalizer.enabled),
            getConfigListEntry(_("Equalizer settings"), self._eq_open_element),
            getConfigListEntry(_("Equalizer audio output"), cfg.equalizer.output),
            getConfigListEntry(_("Radio default country"), cfg.radio.default_country),
            getConfigListEntry(_("Radio default language"), cfg.radio.default_language),
            getConfigListEntry(_("Radio station limit (0 = unlimited)"), cfg.radio.search_limit),
            getConfigListEntry(_("Unlimited results for own language"), cfg.radio.unlimited_for_own_language),
            getConfigListEntry(_("Radio history size"), cfg.radio.history_size),
            getConfigListEntry(_("Resume radio station on start"), cfg.radio.resume_on_start),
            getConfigListEntry(_("Auto-play previous channel on Internet Radio"), cfg.radio.auto_resume_on_select),
            getConfigListEntry(
                _("Use ExtEplayer3 for radio")
                + (_(" (installed)") if compatibility.isExtEplayer3Available() else _(" (NOT installed)")),
                cfg.radio.use_exteplayer3,
            ),
            getConfigListEntry(_("Yle EPG app_id"), cfg.epg.yle_app_id),
            getConfigListEntry(_("Yle EPG app_key"), cfg.epg.yle_app_key),
            getConfigListEntry(_("Podcast search limit"), cfg.podcast.search_limit),
            getConfigListEntry(_("Recording folder"), cfg.recording.folder),
            getConfigListEntry(_("AcoustID application key"), cfg.recognition.acoustid_key),
            getConfigListEntry(_("AcoustID user key (for submitting)"), cfg.recognition.acoustid_user_key),
            getConfigListEntry(_("fpcalc path (empty = automatic)"), cfg.recognition.fpcalc_path),
            getConfigListEntry(_("Radio time shift"), cfg.radio.timeshift),
            getConfigListEntry(_("Time shift length (minutes)"), cfg.radio.timeshift_minutes),
            getConfigListEntry(_("Podcast Index API key"), cfg.podcast.podcastindex_api_key),
            getConfigListEntry(_("Podcast Index API secret"), cfg.podcast.podcastindex_api_secret),
            getConfigListEntry(_("Log station codec info (Internet Radio)"), cfg.logging.log_station_codecs),
            getConfigListEntry(_("Logging level"), cfg.logging.developer_level),
            getConfigListEntry(_("Restore default settings"), self._restore_element),
        ]

        self.list = entries

        self["config"].setList(self.list)

        self._last_visibility_state = (cfg.appearance.theme.value == "custom",)

    # ------------------------------------------------------------------

    # Device test round 59 -- one short help line per setting, shown
    # in the new "info" widget as the selection moves. Keyed by the
    # exact translated label text used above in _buildList() (matches
    # what self["config"].getCurrent()[0] returns for the selected
    # row) -- one entry ("Use ExtEplayer3 for radio") has a dynamic
    # "(installed)"/"(NOT installed)" suffix appended at build time,
    # so it's matched by prefix instead of exact equality below.
    #
    # Round 108, per direct request (info text reportedly still not
    # visible on every test since round 59, despite two earlier
    # attempts that never actually addressed this): this used to be a
    # class-level dict, meaning its own _("...") calls only ever ran
    # ONCE, at module-import time -- before the correct language was
    # necessarily settled on yet, and never again afterwards even if
    # the box's own system language is later changed live (this
    # project's own established, no-restart-needed design).
    # _buildList()'s own labels, by contrast, call _("...") fresh
    # every time it runs (inside __init__, by which point the correct
    # language IS already loaded) -- so the label shown in the list
    # and this dict's own keys could easily end up in two different
    # languages, meaning .get(label) below could never find a match at
    # all. Turned into a method rebuilding the dict fresh on every
    # call instead, exactly like _buildList() itself already does for
    # the labels.
    def _buildSettingDescriptions(self):

        return {
        _("Startup directory"): _(
            "The file Browser shows this folder's contents by default. Selected via the file browser with OK."
        ),
        _("Music Library directory"): _(
            "The Music Library is built from the audio files under this folder. Selected via the file browser with OK."
        ),
        _("Hidden files"): _("Whether the file Browser also shows hidden files (default: no)."),
        _("Show in main menu (restart required)"): _(
            "Lets you launch the program directly from the main menu. (Default: no)"
        ),
        _("Skin"): _(
            "The program's appearance (default: Light). Test Skin lets you try out a new one safely -- see "
            "SKIN_ELEMENTS.md in its own folder."
        ),
        _("Show upper hint row"): _(
            "Shows the OK/MENU/EPG-INFO/HELP/EXIT text row above the colour-button row at the bottom of each "
            "screen. The colour buttons and their own icons stay visible either way (default: yes)."
        ),
        _("Return to start of playlist"): _(
            "When the playlist ends, start playing it again from the beginning (default: no)."
        ),
        _("Automatically play next track"): _(
            "Play the next track in the playlist once the previous one has finished (default: yes)."
        ),
        _("Seek step (seconds)"): _(
            "During playback, seeking jumps this many seconds when you press the seek or page-arrow key (default: 30)."
        ),
        _("Lyrics offset step (seconds)"): _(
            "If you want to change the timing of the scrolling lyrics, the UP/DOWN keys shift the timing by this "
            "much each press."
        ),
        _("Use ffprobe for codec info"): _(
            "Used to find out bitrate info for radio stations, podcasts and local music, and to detect compatibility "
            "issues in a stream."
        ),
        _("Radio default country"): _(
            "This region shows second in Internet Radio's own language list, right after \"Any\" (default: none). "
            "Set from the Internet Radio screen by selecting a region and pressing OK."
        ),
        _("Radio default language"): _(
            "This language shows second in Internet Radio's own region list, right after \"Any\" (default: none). "
            "Set from the Internet Radio screen by selecting a language and pressing OK."
        ),
        _("Radio station limit (0 = unlimited)"): _(
            "The RadioBrowser database can hold a lot of stations. This can limit the search, keeping your own "
            "database small (default: 0). Values over 50000 may cause problems on some receivers when the "
            "saved station list is read back into memory."
        ),
        _("Unlimited results for own language"): _(
            "Even while limiting the database, you can still search for all stations in your own current language "
            "(default: yes)."
        ),
        _("Radio history size"): _("At most this many stations are kept in the history list (default: 20)."),
        _("Resume radio station on start"): _(
            "If yes, starting the program goes straight into playing the previous radio station (default: no)."
        ),
        _("Auto-play previous channel on Internet Radio"): _(
            "If yes, choosing Internet Radio from the source menu resumes the last-played station right away. "
            "If no, it opens the channel search list instead (default: yes)."
        ),
        _("Use ExtEplayer3 for radio"): _(
            "May help some radio stations play correctly (default: no)."
        ),
        _("Yle EPG app_id"): _(
            "If you want radio EPG for Yle's own stations, put your app_id here, from https://developer.yle.fi/"
        ),
        _("Yle EPG app_key"): _(
            "If you want radio EPG for Yle's own stations, put your app_key here, from https://developer.yle.fi/"
        ),
        _("AcoustID application key"): _(
            "Used by OK menu > Identify song. Leave empty to use the key bundled with the plugin, or get your own "
            "free key at https://acoustid.org/new-application (register an application, copy its API key here)."
        ),
        _("AcoustID user key (for submitting)"): _(
            "Needed for OK menu > Submit fingerprint to AcoustID (adds your own music to the AcoustID database). "
            "Get it free: sign in at https://acoustid.org/login (a MusicBrainz account works), then open "
            "https://acoustid.org/api-key and copy 'Your API key' here. It is personal; do not share it."
        ),
        _("fpcalc path (empty = automatic)"): _(
            "Song identification uses the fingerprint tool bundled with the plugin. Only if you have Chromaprint's "
            "fpcalc installed and want to use it instead, enter its full path; leave empty for automatic."
        ),
        _("Equalizer"): _(
            "A 10-band equalizer for everything MediaPlayer3 plays. When switched on, the program checks that the "
            "needed GStreamer packages are installed and offers to install them. Playback then runs through "
            "MediaPlayer3's own audio pipeline (default: no)."
        ),
        _("Equalizer settings"): _("Opens the equalizer: choose a preset or adjust the ten frequency bands with LEFT/RIGHT."),
        _("Equalizer audio output"): _(
            "Which GStreamer audio sink the equalizer uses. Automatic tries ALSA first. Change it only if there is "
            "no sound with the equalizer on."
        ),
        _("Radio time shift"): _(
            "If yes, the playing radio station is buffered on disk (in the recording folder) so you can pause and "
            "rewind it; the total time grows while you listen and the remaining time shows the delay behind live. "
            "Needs a recording folder on a disk or USB stick (default: yes)."
        ),
        _("Time shift length (minutes)"): _(
            "How much of the station is kept in the buffer. Older audio is deleted automatically "
            "(default: 120, 5-480). 120 minutes of a 128 kbit/s station needs about 120 MB."
        ),
        _("Recording folder"): _(
            "Folder where radio recordings are saved (a Radio sub-folder is used). "
            "Leave empty for the default: a Recordings folder in MediaPlayer3's own data folder on disk/USB."
        ),
        _("Podcast search limit"): _(
            "Maximum number of podcasts requested from Podcast Index per search or popular-podcasts fetch "
            "(10-1000, default 1000)."
        ),
        _("Podcast Index API key"): _(
            "If you want to search podcasts from the Podcast Index service, put your key here, from "
            "https://api.podcastindex.org/"
        ),
        _("Podcast Index API secret"): _(
            "If you want to search podcasts from the Podcast Index service, put your secret here, from "
            "https://api.podcastindex.org/"
        ),
        _("Log station codec info (Internet Radio)"): _("(Default: yes)"),
        _("Restore default settings"): _(
            "Press OK to set every setting back to its default value. Your API keys (AcoustID, Podcast Index, Yle) "
            "are kept. Internet Radio then uses the region of the receiver's time zone as its default region."
        ),
        _("Logging level"): _(
            "If you want to look into the program's own behaviour and errors in more depth, choose verbose."
        ),
    }

    def _updateSettingInfo(self) -> None:

        try:
            current = self["config"].getCurrent()

        except Exception:

            current = None

        if not current:

            self["info"].setText("")

            return

        label = current[0]

        descriptions = self._buildSettingDescriptions()

        description = descriptions.get(label)

        if description is None:

            # The one dynamic-suffix entry ("Use ExtEplayer3 for
            # radio (installed)"/"(NOT installed)") won't match the
            # dict's own exact key -- match by prefix instead.
            for key, value in descriptions.items():

                if label.startswith(key):

                    description = value

                    break

        self["info"].setText(description or "")

    # ------------------------------------------------------------------

    def selectionChanged(self) -> None:

        ConfigListScreen.selectionChanged(self)

        self._updateSettingInfo()

    # ------------------------------------------------------------------

    def keyUp(self) -> None:
        """
        Round 109, per direct request (a real device screenshot: the
        info text showed the FIRST row's own description correctly,
        but never changed when moving to a different row) --
        ConfigListScreen's own selectionChanged() (called via its own
        "config" widget's onSelectionChanged callback list) apparently
        isn't actually firing on plain UP/DOWN navigation on this
        receiver, only selectionChanged()'s own call from round 108's
        own onShown-time and keyLeft/keyRight-time paths ever ran.
        Explicit keyUp()/keyDown() overrides here guarantee the info
        text refreshes on every row change regardless of whether
        onSelectionChanged's own wiring does, matching this class's
        own existing keyLeft()/keyRight() pattern exactly.
        """

        logger.verbose("[SettingsScreen] UP pressed.")

        ConfigListScreen.keyUp(self)

        self._updateSettingInfo()

    # ------------------------------------------------------------------

    def keyDown(self) -> None:

        logger.verbose("[SettingsScreen] DOWN pressed.")

        ConfigListScreen.keyDown(self)

        self._updateSettingInfo()

    # ------------------------------------------------------------------
    # Background image (device test round 59 -- simpler than every
    # other converted screen: a single state, decoded once, no
    # per-focus swapping needed.)
    # ------------------------------------------------------------------

    def _decodeBackgroundImage(self) -> None:

        if self["background"].instance is None:

            logger.verbose("[SettingsScreen] background widget not ready yet, retrying decode shortly.")

            retry_timer = eTimer()

            retry_timer.callback.append(self._decodeBackgroundImage)

            retry_timer.start(100, True)

            self._pending_background_retry_timer = retry_timer

            return

        image_path = resolve_skin_asset_path(
            self._skin_variant,
            _resolveSettingsResolutionTier(self._screen_width),
            "settings_background.png",
        )

        try:
            width, height = self._screen_width, self._screen_height

            aspect = AVSwitch().getFramebufferScale()

            self._background_picload.setPara((width, height, aspect[0], aspect[1], False, 1, "#00000000"))

            if self._background_picload.startDecode(image_path) != 0:
                raise RuntimeError("startDecode() reported failure")

        except Exception as error:

            logger.verbose(f"[SettingsScreen] Unable to decode background image {image_path}: {error}")

    # ------------------------------------------------------------------

    def _onBackgroundImageDecoded(self, picture_info=None) -> None:

        try:
            pixmap = self._background_picload.getData()

            if pixmap is None:
                return

            self["background"].instance.setPixmap(pixmap)

            self["background"].show()

        except Exception as error:

            logger.verbose(f"[SettingsScreen] Unable to apply decoded background image: {error}")

    # ------------------------------------------------------------------
    # Event Handlers (SETTINGSSCREEN_SPEC.md section 7)
    # ------------------------------------------------------------------

    def keyLeft(self) -> None:

        logger.verbose("[SettingsScreen] LEFT pressed.")

        # Round 100, per direct request (still seeing the virtual
        # keyboard despite round 99's own number-key block): LEFT/
        # RIGHT on a plain ConfigText both enter Enigma2's own default
        # inline text-edit too, the same as a number key did before --
        # just a different trigger for the exact same underlying
        # problem round 99 already root-caused (these two fields are
        # browse-only, never meant to be typed at all). Guarded here
        # the same way keyNumberGlobal() already is.
        if self._directoryPickerTarget() is not None:

            logger.verbose("[SettingsScreen] Ignored LEFT on a browse-only directory field.")

            return

        ConfigListScreen.keyLeft(self)

        self._afterChange()

    # ------------------------------------------------------------------

    def keyRight(self) -> None:

        logger.verbose("[SettingsScreen] RIGHT pressed.")

        if self._directoryPickerTarget() is not None:

            logger.verbose("[SettingsScreen] Ignored RIGHT on a browse-only directory field.")

            return

        ConfigListScreen.keyRight(self)

        self._afterChange()

    # ------------------------------------------------------------------

    def keyOK(self) -> None:

        logger.verbose("[SettingsScreen] OK pressed.")

        # Build 0006 (device test round 3) -- Startup directory is
        # picked via a directory browser instead of typed text,
        # requested after real device feedback ("Voisiko settings -
        # startup directory valita browserilla, kuten tiedostot?").
        # Build 0008 -- Music Library directory uses the exact same
        # picker, requested the same way ("Asetuksissa voisi olla
        # music library kansion valinta samalla tavalla kuin on
        # browserilla").
        directory_config = self._directoryPickerTarget()

        if directory_config is not None:

            self._openDirectoryPicker(directory_config)

            return

        # Round 104, per direct request: Radio's own default country/
        # language rows now open Internet Radio itself instead of
        # doing nothing useful here -- the actual setting only ever
        # happens there anyway (round 100's own "Set as Radio default
        # language/country" on the Language/Region panel), so Settings
        # just navigates to where that's actually done, the same way
        # it already navigates to a directory browser for the two
        # directory fields above rather than trying to replicate that
        # picker inline.
        if self._isRadioDefaultTarget():

            self._log("Opening Internet Radio to set the Radio default there.")

            self.session.open(RadioBrowserScreen, None)

            return

        if self._isEqualizerOpenTarget():

            from .equalizerscreen import EqualizerScreen

            self.session.open(EqualizerScreen)

            return

        if self._isRestoreTarget():

            self.session.openWithCallback(
                self._restoreDefaultsConfirmed,
                MessageBox,
                _("Restore all settings to their defaults? Your API keys are kept."),
                MessageBox.TYPE_YESNO,
                default=False,
            )

            return

        current = self.getCurrentEntry()

        previous_value = self.getCurrentValue()

        ConfigListScreen.keyOK(self)

        self._log(f"Configuration updated: {current}")

        if self._developerVerbose():

            self._log(f"Previous value: {previous_value}")

        self._afterChange()

    # ------------------------------------------------------------------

    def keyNumberGlobal(self, number) -> None:
        """
        Round 98, per direct request -- a device log's own full
        stack-trace dump at hang time proved a number key pressed
        directly on the Startup/Music Library directory entry hung
        the whole receiver: Enigma2's own ConfigListScreen routes
        digit keys straight to the focused ConfigText's own inline
        text-edit (bypassing keyOK() above entirely), which let an
        arbitrary, invalid value get typed in; _openDirectoryPicker()
        then hung inside LocationBox's own directory resolution when
        given that corrupted value later. That call site is now
        defensively validated too (falls back to a safe default
        directory instead of ever hanging again), but the real fix is
        here: these two fields are meant to be set only via the
        directory browser ("Valitaan tiedostoselaimella OK-napilla"),
        never typed, so digit keys are simply ignored on them.
        """

        if self._directoryPickerTarget() is not None:

            logger.verbose("[SettingsScreen] Ignored a number key on a browse-only directory field.")

            return

        ConfigListScreen.keyNumberGlobal(self, number)

    # ------------------------------------------------------------------

    def _directoryPickerTarget(self):
        """
        Return the ConfigText element the directory browser should
        edit, if the currently selected entry is one of the
        directory-valued settings (Startup directory / Music Library
        directory) -- otherwise None.
        """

        try:
            current = self["config"].getCurrent()

            if current is None or len(current) <= 1:
                return None

            element = current[1]

            if element is cfg.general.startup_directory or element is cfg.library.scan_directory:
                return element

            return None

        except Exception as error:

            logger.verbose(f"[SettingsScreen] Unable to check current entry: {error}")

            return None

    # ------------------------------------------------------------------

    def _isRadioDefaultTarget(self) -> bool:
        """
        Round 104 -- whether the currently selected entry is Radio
        default country/language, mirroring _directoryPickerTarget()'s
        own shape (same try/except-guarded getCurrent() lookup) but
        returning a plain bool, since keyOK() only needs to know
        whether to navigate away, not which of the two it is.
        """

        try:
            current = self["config"].getCurrent()

            if current is None or len(current) <= 1:
                return False

            element = current[1]

            return element is cfg.radio.default_country or element is cfg.radio.default_language

        except Exception as error:

            logger.verbose(f"[SettingsScreen] Unable to check current entry: {error}")

            return False

    # ------------------------------------------------------------------

    def equalizerPressed(self) -> None:
        """BLUE: open the equalizer band editor."""

        from .equalizerscreen import EqualizerScreen

        self.session.open(EqualizerScreen)

    # ------------------------------------------------------------------

    def _isEqualizerOpenTarget(self) -> bool:

        try:
            current = self["config"].getCurrent()
            return bool(current) and len(current) > 1 and current[1] is self._eq_open_element
        except Exception:
            return False

    # ------------------------------------------------------------------

    def _checkEqualizerEnabled(self) -> None:
        """1.6.000: when the equalizer was just switched on, verify its packages and offer to install them."""

        enabled = bool(cfg.equalizer.enabled.value)

        was_enabled = self._eq_was_enabled

        self._eq_was_enabled = enabled

        if not enabled or was_enabled:
            return

        ok, missing = equalizer.checkDependencies()

        if ok:
            return

        self.session.openWithCallback(
            self._equalizerInstallChoice,
            MessageBox,
            _("The equalizer needs software that is not installed yet:") + "\n" + "\n".join(missing[:4])
            + "\n\n" + _("Install it now? This downloads packages from the receiver's feed."),
            MessageBox.TYPE_YESNO,
            default=True,
        )

    def _equalizerInstallChoice(self, confirmed) -> None:

        if not confirmed:

            self._equalizerOff()

            return

        ok, report = equalizer.installDependencies()

        if ok:

            message = _("The equalizer is ready to use.")

        else:

            self._equalizerOff()

            message = _("The equalizer could not be enabled. If packages were installed, restart the receiver's "
                        "GUI and try again.") + "\n\n" + report

        self.session.open(MessageBox, message, MessageBox.TYPE_INFO)

    def _equalizerOff(self) -> None:

        cfg.equalizer.enabled.value = False

        self._eq_was_enabled = False

        self._buildList()

    # ------------------------------------------------------------------

    def _isRestoreTarget(self) -> bool:

        try:
            current = self["config"].getCurrent()
            return bool(current) and len(current) > 1 and current[1] is self._restore_element
        except Exception:
            return False

    # ------------------------------------------------------------------

    # settings that hold the user's own credentials; "Restore default settings" leaves them alone
    _CREDENTIAL_KEYS = (
        "recognition.acoustid_key",
        "recognition.acoustid_user_key",
        "podcast.podcastindex_api_key",
        "podcast.podcastindex_api_secret",
        "epg.yle_app_id",
        "epg.yle_app_key",
    )

    def _restoreDefaultsConfirmed(self, confirmed) -> None:

        if not confirmed:
            return

        kept = {key: config_manager.get(key, "") for key in self._CREDENTIAL_KEYS}

        config_manager.reset_defaults()

        for key, value in kept.items():
            try:
                config_manager.set(key, value)
            except Exception as error:
                self._log(f"Could not keep {key}: {error}")

        config_manager.save()

        self._log("Settings restored to defaults (API keys kept).")

        # apply skin/theme and rebuild the list with the new values
        self._afterChange()

        self._buildList()

        self.session.open(MessageBox, _("Default settings restored."), MessageBox.TYPE_INFO, timeout=3)

    # ------------------------------------------------------------------

    def infoPressed(self) -> None:
        """
        Round 139 -- renamed from helpPressed(); opens GuideScreen
        with SettingsScreen's own context-sensitive information
        document. This also replaces round 132's own dead infoPressed()
        (which showed the current setting's name/value instead --
        unreachable since round 132 moved EPG/INFO to open help
        content here; removed as part of this rename rather than left
        in place any longer).
        """

        logger.verbose("[SettingsScreen] INFO pressed.")

        title, content = guide_manager.getGuide("settingsscreen")

        self.session.open(GuideScreen, title, content)

    # ------------------------------------------------------------------

    def clearRadioHistoryPressed(self) -> None:
        """
        Build 0007 -- BUILD_0007_PLAN.md "History may be cleared from
        Settings." Bound to YELLOW: a genuinely occasional, optional
        action, unlike core navigation, so a colour button is a
        reasonable fit here.
        """

        logger.verbose("[SettingsScreen] YELLOW pressed.")

        self.session.openWithCallback(
            self._radioHistoryClearConfirmed,
            MessageBox,
            _("Clear Internet Radio listening history?"),
            MessageBox.TYPE_YESNO,
        )

    # ------------------------------------------------------------------

    def _radioHistoryClearConfirmed(self, confirmed) -> None:

        if not confirmed:
            return

        internetradio_manager.clearHistory()

        self._log("Radio history cleared.")

    # ------------------------------------------------------------------

    def _openDirectoryPicker(self, target_config) -> None:
        """
        Round 99, per direct request: opens this project's own
        BrowserScreen (as a plain directory picker -- playback_
        controller=None, see that screen's own round-99 docstring)
        instead of Enigma2's stock LocationBox, so the user picks the
        directory with the exact same file browser used everywhere
        else in the app, and confirms it via "Set as startup
        directory"/"Set as Music Library directory" in that screen's
        own directory OK menu -- which writes straight to config_
        manager itself, so there's no path to hand back here; this
        screen only needs to refresh its own list on return in case
        the value changed (_directoryPickerClosed()).

        Round 98's own defensive validation (falling back to
        default_media_directory() for a corrupted stored value) is
        kept for LocationBox's sake in case a future round ever needs
        it again, but BrowserScreen itself never receives that value
        at all -- it opens at its own default starting directory,
        independent of whatever the current (possibly still invalid,
        pre-round-98) config value is.
        """

        label = _("Startup directory") if target_config is cfg.general.startup_directory else _("Music Library directory")

        self._log(f"Opening Browser as a directory picker for {label}.")

        self.session.openWithCallback(
            self._directoryPickerClosed,
            BrowserScreen,
            None,
        )

    # ------------------------------------------------------------------

    def _directoryPickerClosed(self, *args) -> None:

        self._log("Directory picker (Browser) closed, refreshing settings list.")

        self._buildList()

    # ------------------------------------------------------------------

    def _afterChange(self) -> None:

        # Build 0006 -- apply skin/theme changes immediately, rather
        # than waiting for a restart, so the user can see the effect
        # right away. Each call falls back safely on its own if the
        # new value turns out to be invalid.
        #
        # Round 140: no language apply-on-change needed here any more
        # -- MediaPlayer3 no longer offers an independent language
        # choice of its own; localization.py's own _() always follows
        # the receiver's own current system language directly (see
        # that file's own round 140 comment for the full reasoning).

        self._checkEqualizerEnabled()

        if cfg.appearance.skin.value != skin_manager.getSkinName():

            skin_manager.loadSkin(cfg.appearance.skin.value)

        if cfg.appearance.theme.value != skin_manager.getThemeName():

            skin_manager.loadTheme(cfg.appearance.theme.value)

        if skin_manager.getThemeName() == "custom":

            skin_manager.setCustomColor("background", cfg.appearance.custom_background_color.value)

        # Developer Mode and the custom theme each show/hide their own
        # extra entry -- rebuild only when that visibility actually
        # changed, so a plain value edit doesn't reset the list
        # widget's cursor position on every keypress.
        visibility_state = (cfg.appearance.theme.value == "custom",)

        if visibility_state != self._last_visibility_state:

            self._buildList()

    # ------------------------------------------------------------------

    def menuPressed(self) -> None:
        """
        Previously opened Main Menu (SETTINGSSCREEN_SPEC.md section
        7), letting MENU jump from Settings to any other destination.

        Round 190, per direct request (Main Menu removed entirely --
        see mainscreen.py's own round 190 comment on menuPressed()):
        every OTHER screen's own MENU now opens SettingsScreen
        directly, and MENU while already on SettingsScreen has
        nowhere meaningful left to go ("open settings" from Settings
        itself is a no-op) -- so this now just saves the current
        configuration, matching what it already did before opening
        Main Menu, and otherwise does nothing. The old
        _mainMenuCallback() this used to hand off to (forwarding a
        chosen destination back to whichever screen opened
        SettingsScreen) is removed along with it -- nothing produces
        that kind of action_id any more anywhere in the plugin.
        """

        logger.verbose("[SettingsScreen] MENU pressed.")

        self._saveConfiguration()

    # ------------------------------------------------------------------

    def exitPressed(self) -> None:
        """
        Save changes and return to the previous screen
        (SETTINGSSCREEN_SPEC.md section 7).
        """

        logger.verbose("[SettingsScreen] EXIT pressed.")

        self._saveConfiguration()

        self._log("Returning to Main Menu.")

        self._close(None)

    # ------------------------------------------------------------------

    def _close(self, result=None) -> None:
        """
        Standard lifecycle close: logs Closing/Closed and returns to
        the previous screen with `result`.
        """

        self._log("Closing")

        self._log("Closed")

        self.close(result)

# End of Part 2
    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _saveConfiguration(self) -> None:

        self._log("Saving configuration.")

        config_manager.save()

        self._log("Configuration saved.")

    # ------------------------------------------------------------------

    def _developerVerbose(self) -> bool:

        from .logger import DEVELOPER_MODE_VERBOSE

        return config_manager.getDeveloperLogLevel() == DEVELOPER_MODE_VERBOSE

    # ------------------------------------------------------------------

    def __repr__(self) -> str:

        return f"SettingsScreen(initialized={self._initialized})"


# ==============================================================================
#
# Build Notes
#
# SettingsScreen communicates only with ConfigurationManager (config.py)
# and Logger. It never talks to PlaybackController, ServiceController,
# Compatibility or NavigationInstance directly, per
# SETTINGSSCREEN_SPEC.md section 8.
#
# "Restore TV service on Exit" always defaults to enabled
# (disable_restore_tv_on_exit == False) and is only ever shown while
# Developer Mode is on, per SETTINGSSCREEN_SPEC.md section 5.
#
# ==============================================================================


# ==============================================================================
# End of file
# ==============================================================================
