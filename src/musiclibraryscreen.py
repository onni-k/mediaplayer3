# ==============================================================================
#
# MediaPlayer3
#
# File        : musiclibraryscreen.py
#
# Description :
#
#     MusicLibraryScreen
#
#     Metadata-based browsing of the local music collection: three
#     panels (Artists/Albums/Tracks), navigation modeled directly on
#     RadioBrowserScreen (Build 0007) -- LEFT/RIGHT switches the
#     active panel, UP/DOWN moves within it, OK plays. Never reads
#     media files or performs playback itself -- always asks
#     LibraryManager for a PlaybackQueue and hands it to the shared
#     PlaybackController, exactly like BrowserScreen/PlaylistScreen/
#     RadioBrowserScreen already do.
#
# Implements :
#
#     MUSICLIBRARY_SCREEN_SPEC.md v0.1
#
# Architecture :
#
#     ARCHITECTURE.md (Build 0008 -- new Screen)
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
# 2026-07-28  Build 0008
#   - Initial version.
# ------------------------------------------------------------------------------

from __future__ import annotations

import os

from enigma import ePicLoad, eTimer

from Components.ActionMap import ActionMap, HelpableActionMap
from Components.AVSwitch import AVSwitch
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

from .compatibility import compatibility
from .config import config_manager
from .guide_manager import guide_manager
from .guide_screen import GuideScreen
from .library_manager import library_manager
from . import background_tasks
from .localization import _
from .logger import logger
from .playlist_manager import playlist_manager
from .paths import RESOURCE_PATH, BUTTON_ICON_PATH
from .skin import resolve_skin_asset_path, to_opaque_skin_color

# Device test round 32 -- icon set provided directly by the user
# (skin_test5.png), cropped to individual 40x40 PNGs (white
# background, matching PANEL_BACKGROUND_COLOR exactly, so no alpha
# transparency is needed when composited onto a panel).
# Device test round 39 -- pre-rendered background images (one per
# active-column state), confirmed working via ePicLoad in rounds
# 36-38's own dedicated experiment.
# Device test round 46 -- reorganized under resources/skins/{variant}/
# {tier}/, matching cfg.appearance.skin's own "light"/"dark" choices
# and SkinManager's existing SKIN_PATH convention (resources/skins/
# default/skin.json already followed this layout; light/dark now have
# their own skin.json alongside their hd/sd image folders). "tier" is
# a resolution class, not an exact size -- HD covers 1280x720 and
# larger (1920x1080, 4K devices all get the same HD source, upscaled
# a little further by ePicLoad rather than needing a distinct asset
# per exact resolution); SD is for genuinely low-resolution
# (720x576-class) devices, so they aren't stuck downscaling a much
# larger HD source for no benefit. Filenames within each folder still
# match self._focus's own three values exactly
# (musiclibrary_{focus}_active.png).
SKIN_VARIANTS = ("light", "dark", "test_skin", "vintage_radio", "jukebox")

DEFAULT_SKIN_VARIANT = "light"

# Device test round 46 -- per-variant colours for every widget this
# screen draws itself (the background images only carry the header/
# hint icon+colour chrome -- everything else, from panel backgrounds
# to body text to the info card's blue labels, still needs an actual
# matching colour here). Dark values sampled directly from the user's
# own dark mockup (skin_test9.png) rather than guessed -- see the
# background-image generation notes in this round's own changelog
# entry for the exact sampled RGB values.
SKIN_PALETTES = {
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
        # Device test round 47 -- re-sourced from the user's own
        # Internet Radio dark mockup (MediaPlayer3_radio_skin_test2.png)
        # after the first dark palette (round 46, sampled from
        # skin_test9.png) came back "a bit too dark" overall. The key
        # difference: that first palette's header_inactive_bg (#17171D)
        # was only ~3-5 units away from its own panel_bg (#14181C) --
        # nearly indistinguishable, which is likely why headers didn't
        # stand out and the whole screen read as flat. This palette's
        # header_inactive_bg is a distinctly lighter, blue-tinted slate
        # (~30 units lighter than panel_bg), giving real hierarchy
        # instead of everything blending into near-black. Every value
        # below is a real sampled colour (mode over a small clean
        # patch, avoiding anti-aliased text edges), not estimated.
        #
        # Device test round 48 -- panel_background_color lightened
        # further (#151820 -> #1C202B) per direct request; selected_
        # row_fg switched from white to a gold/amber sampled from the
        # same radio mockup's own selected-item text (peak pixel
        # (199,172,78) in the "Arrow Classic Rock" row, avoiding
        # anti-aliased edges the same way the rest of this palette
        # was sampled).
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
# SKIN_VARIANTS whitelist, letting it become the active variant, but
# never added a matching entry HERE, in the separate dict that
# actually supplies its colour palette) -- test_skin starts out
# visually identical to Dark, and stays in sync with any future
# change to Dark's own palette automatically, since this is a
# reference to the same dict, not a copy of it.

# Round 149, per direct request ("test_skinin muiden ikkunoiden
# väriteema mainscreenin mukaiseksi"): see browserscreen.py's own
# round 149 comment for the full reasoning -- same amber/brass values
# copied from MainScreen's own test_skin palette, same key set as
# this screen's own existing Light/Dark palettes.
SKIN_PALETTES["test_skin"] = {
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
SKIN_PALETTES["vintage_radio"] = {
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
SKIN_PALETTES["jukebox"] = {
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


def _resolveSkinVariant() -> str:

    variant = config_manager.get("appearance.skin", DEFAULT_SKIN_VARIANT)

    if variant not in SKIN_VARIANTS:
        # "default" (the pre-round-46 placeholder value, still the
        # cfg-wide default) and any future/unrecognised value both
        # fall back here -- matches SkinManager.loadSkin()'s own
        # "unknown skin -> fall back, never raise" convention.
        return DEFAULT_SKIN_VARIANT

    return variant


def _resolveResolutionTier(screen_width: int) -> str:

    return "hd" if screen_width >= 1000 else "sd"


PANELS = ("artists", "albums", "tracks")

# CHANNEL UP/DOWN jump this many entries at once -- same convenience
# feature RadioBrowserScreen added after real device testing (long
# lists are slow to scroll one entry at a time). PROVISIONAL for this
# screen specifically: CH+/CH- is itself unconfirmed to even reach
# RadioBrowserScreen on real hardware (Build 0007, device test rounds
# 4-9) -- left in as harmless best-effort, same reasoning as there.
PAGE_STEP = 15

# Round 225, per direct request: port of RadioBrowserScreen's own
# round 215 fix (see its own PAGE_JUMP_RELEASE_MS for the full
# reasoning), now confirmed effective there via real device logs --
# a held CH-/CH+ key's repeat events can drift onto "artists" (the
# first widget this screen builds) instead of whichever panel is
# actually focused, the same way RadioBrowserScreen's "stations"
# panel did. Pins a page-jump burst to whichever panel was focused
# when it started, released this many milliseconds after the last
# repeat event.
PAGE_JUMP_RELEASE_MS = 400

# Round 225: port of RadioBrowserScreen's own round 218 drift-
# correction timer -- see its own DRIFT_CORRECTION_INTERVAL_MS for the
# full reasoning. Polls "artists" own position frequently enough to
# catch each individual native drift step shortly after it happens,
# reverses it there, and replays the same movement on whatever panel
# is actually locked.
DRIFT_CORRECTION_INTERVAL_MS = 80

# Round 225: port of RadioBrowserScreen's own round 220 fix -- see its
# own DRIFT_WATCHDOG_INITIAL_MS for the full reasoning. Gives the
# drift timer's very first tick a much longer grace period than a
# plain key-repeat gap, covering Enigma2's own initial repeat delay,
# before falling back to the tighter PAGE_JUMP_RELEASE_MS cadence once
# real drift has actually started happening.
DRIFT_WATCHDOG_INITIAL_MS = 1500


class MusicLibraryScreen(Screen, HelpableScreen):
    """
    Metadata-based music browsing, search and playback queue
    generation (Build 0008).
    """

    SPECIFICATION_VERSION = "0.1"

    DESIGN_WIDTH = 1672
    DESIGN_HEIGHT = 941

    # ------------------------------------------------------------------

    def _buildSkin(self, width: int, height: int) -> str:
        """
        Device test round 39 -- full rewrite using pre-rendered
        background images (resources/backgrounds/musiclibrary_*.png,
        supplied directly by the user) instead of composing the
        column headers, hint row, and highlighting from individual
        widgets. Confirmed viable in rounds 36-38's own dedicated
        experiment: a static Pixmap's pixmap= attribute does NOT
        scale a mismatched source image at all, but ePicLoad (already
        proven for cover art since Build 0005) scales correctly,
        filling its target box exactly when the source image's own
        aspect ratio matches the box's -- see _decodeBackgroundImage()
        below, which reuses that exact mechanism.

        Design canvas deliberately set to the background images' own
        native pixel size (1672x941, matching their own ~16:9 aspect
        ratio) rather than an arbitrary smaller design resolution, so
        every rect() coordinate in this method can be read directly
        off the source images' own measured pixel boundaries with no
        extra conversion arithmetic -- confirmed by measuring every
        boundary used below directly from the actual image files
        (colour-transition scans), not estimated by eye.

        Column header bars, their icons, their active/inactive
        colouring, and the entire hint row are now part of the
        background image itself, not real widgets -- removed
        entirely: title_bg_normal/active, the per-column icon
        widgets, title_normal/active label pairs, and all six
        hint_icon_*/hint_text_* pairs from round 33. Only the
        genuinely dynamic content stays as real widgets: the three
        MenuLists, the "Musiikkikirjasto" title (not present in the
        reference images, kept as a separate overlay in their own
        empty top margin), and the info card's text fields.
        """

        sx = width / MusicLibraryScreen.DESIGN_WIDTH
        sy = height / MusicLibraryScreen.DESIGN_HEIGHT

        # Device test round 40 -- a device screenshot showed the
        # background image decoded far larger than the actual screen,
        # overflowing off the right/bottom edges. _buildSkin() is
        # called with the exact real device width/height Enigma2 itself
        # is about to render at -- storing them here and using them
        # directly for ePicLoad's setPara() (_decodeBackgroundImage())
        # sidesteps whatever self["background"].instance.size() was
        # actually returning at decode time, rather than trying to
        # explain that discrepancy without a live device to inspect.
        self._screen_width = width

        self._screen_height = height

        # Device test round 46 -- resolved once here (not per-widget)
        # and stored on self so _decodeBackgroundImage() picks the
        # matching image set without re-reading the config setting
        # mid-session; a variant change only takes effect on next
        # screen open, matching how cfg.appearance.theme's own changes
        # already work for every other screen (SettingsScreen's own
        # apply step, not a live in-place re-skin).
        self._skin_variant = _resolveSkinVariant()

        palette = SKIN_PALETTES[self._skin_variant]

        panel_background_color = to_opaque_skin_color(palette["panel_background_color"])
        panel_text_color = palette["panel_text_color"]

        # Round 152, per direct request: see browserscreen.py's own
        # round 151 comment for the full reasoning -- the user
        # initially asked to leave this screen out of that round since
        # the mismatch wasn't visible here yet, then asked for it
        # after all once confirmed this screen has the identical
        # hardcoded scrollbarBackgroundColor. No "info"-style widget
        # exists in this screen at all (confirmed by grep), so only
        # the scrollbar half of round 151's own fix applies here.
        scrollbar_bg = "#3A2E1A" if self._skin_variant in ("test_skin", "vintage_radio", "jukebox") else "#E0E0E0"

        def rect(x, y, w, h):
            return f'position="{int(x * sx)},{int(y * sy)}" size="{int(w * sx)},{int(h * sy)}"'

        def font(size):
            return f'font="Bold;{max(10, int(size * sx))}"'

        # Round 192, per direct request: see browserscreen.py's own
        # round 192 comment for the full reasoning -- same two-row
        # system_skin hint bar, adapted to this screen's own
        # genuinely-bound RED/GREEN/YELLOW/BLUE (all four bound here).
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
                    {font(24)}
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(x_menu, 846, 300, 35)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(x_info, 846, 300, 35)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_help"
                    {rect(x_help, 846, 210, 35)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{hint_color}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(x_exit, 846, 190, 35)}
                    {font(24)}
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
                    {rect(82, 874, 313, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_updown"
                    {rect(447, 874, 254, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_ok"
                    {rect(753, 874, 141, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_info"
                    {rect(946, 874, 167, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_menu"
                    {rect(1165, 874, 210, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>

            <widget name="hint_text_exit"
                    {rect(1427, 874, 193, 63)}
                    {font(24)}
                    valign="center"
                    foregroundColor="{palette['hint_fg']}"
                    transparent="1"/>
            """

        return f"""
        <screen name="MusicLibraryScreen" position="0,0" size="{width},{height}" backgroundColor="{panel_background_color}" flags="wfNoBorder">

            <!-- Round 96: same zPosition fix as MainMenu/
                 LyricsFullscreenScreen's own round 95/96 fix for a
                 title flashing then hiding behind this background
                 once its own async decode completes; explicit,
                 permanent z-order pin, immune to decode timing. -->
            <widget name="background"
                    {rect(0, 0, 1672, 941)}
                    zPosition="-1"
                    alphatest="blend"/>

            <!-- Device test round 45: user request: header/hint
                 text moved out of the background images entirely and
                 back into real widgets, so switching the app's
                 language actually re-translates them (baked-in image
                 text can't). The background images now only carry
                 the icon+colour chrome; every position/colour below
                 is taken directly from the same pixel measurements
                 used to build those images, so text lines up with
                 its own icon exactly. Column headers keep the round
                 34 normal/active pair pattern (dark text on the
                 light-blue inactive header has poor contrast against
                 the more saturated active blue header, and vice
                 versa): toggled the same way in
                 _updateColumnHighlighting() the old widget-only
                 version already did. -->

            <widget name="artists_title_normal"
                    {rect(135, 80, 383, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="artists_title_active"
                    {rect(135, 80, 383, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="albums_title_normal"
                    {rect(652, 80, 422, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="albums_title_active"
                    {rect(652, 80, 422, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            <widget name="tracks_title_normal"
                    {rect(1207, 80, 403, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_inactive_fg']}"
                    transparent="1"/>

            <widget name="tracks_title_active"
                    {rect(1207, 80, 403, 57)}
                    {font(34)}
                    valign="center"
                    foregroundColor="{palette['header_active_fg']}"
                    transparent="1"/>

            {hint_bar_xml}

            <widget name="status"
                    {rect(60, 19, 1550, 55)}
                    {font(34)}
                    halign="center"
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="artists"
                    {rect(40, 138, 498, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="albums"
                    {rect(557, 138, 537, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="tracks"
                    {rect(1112, 138, 518, 518)}
                    backgroundColor="{palette['list_background_color']}"
                    foregroundColor="{panel_text_color}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarBackgroundColor="{scrollbar_bg}"
                    scrollbarMode="showOnDemand"/>

            <widget name="info_title"
                    {rect(60, 702, 1550, 42)}
                    {font(28)}
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="info_artist_label"
                    {rect(60, 752, 160, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{palette['info_label_fg']}"
                    transparent="1"/>

            <widget name="info_artist_value"
                    {rect(230, 752, 540, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="info_album_label"
                    {rect(820, 752, 160, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{palette['info_label_fg']}"
                    transparent="1"/>

            <widget name="info_album_value"
                    {rect(990, 752, 600, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="info_genre_label"
                    {rect(60, 796, 160, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{palette['info_label_fg']}"
                    transparent="1"/>

            <widget name="info_genre_value"
                    {rect(230, 796, 540, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

            <widget name="info_year_label"
                    {rect(820, 796, 160, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{palette['info_label_fg']}"
                    transparent="1"/>

            <widget name="info_year_value"
                    {rect(990, 796, 600, 36)}
                    {font(20)}
                    valign="center"
                    foregroundColor="{panel_text_color}"
                    transparent="1"/>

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

        self._focus = "artists"

        # Round 225: port of RadioBrowserScreen's own round 215/218/
        # 222 state -- see PAGE_JUMP_RELEASE_MS's own comment above
        # for the full reasoning.
        self._page_jump_start_focus = None

        self._page_jump_release_timer = eTimer()

        self._page_jump_release_timer.callback.append(self._clearPageJumpFocus)

        self._artists_drift_timer = eTimer()

        self._artists_drift_timer.callback.append(self._correctArtistsDrift)

        self._artists_drift_baseline = None

        self._artists_nudge_direction = 0

        # Round 133, per direct request (GREEN/RED add/remove the
        # selected artist's/album's/track's own tracks to a playlist):
        # this screen's own equivalent of BrowserScreen's/MainScreen's
        # own self._current_playlist_name.
        self._current_playlist_name = None

        self._artists = []
        self._albums = []
        self._tracks = []

        self._search_query = ""

        self._initialized = False

        self._log("Created")

        self._initialize()

        # Round 217: same root cause and fix as RadioBrowserScreen's
        # own round 217 (see its focusPrevious()'s comment for the
        # full device-log evidence) -- self._focus is only this
        # screen's own logical bookkeeping; nothing here ever called
        # setFocus()/canFocus()/selectionEnabled() either, so Enigma2's
        # real native GUI focus never actually left "artists" (the
        # first widget created), and a held CH-/CH+ repeat could drift
        # onto it the same way. onShown is the already-proven safe
        # deferred hook (see plugin.py's own history of a crash from
        # an unverified onLayoutFinish call).
        self.onShown.append(self._onShown)

    # ------------------------------------------------------------------

    def _onShown(self) -> None:
        """
        Round 217: see __init__'s own comment -- sets Enigma2's real
        native GUI focus to match self._focus's own startup default
        ("artists") the first time this screen is actually shown.
        """

        self._setRealFocus(self._focus)

    # ------------------------------------------------------------------

    def _log(self, message: str) -> None:

        logger.info("[MusicLibrary] %s", message)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _initialize(self) -> None:

        self._log("Initializing")

        # Device test round 39 -- background image (one of three,
        # swapped per _focus -- see _decodeBackgroundImage()) replaces
        # the column header bg/icon/title widgets and the whole hint
        # row entirely; must be added to self before every widget that
        # should paint on top of it, same paint-order rule as before
        # (Round 7's own lesson), just with a single background layer
        # now instead of per-column bg pairs.
        self["background"] = Pixmap()

        self._background_picload = ePicLoad()

        compatibility.connectPictureDataSignal(self._background_picload, self._onBackgroundImageDecoded)

        # Cache of already-decoded background pixmaps, keyed by focus
        # state -- avoids re-running ePicLoad's own (real, if brief)
        # async decode every time the user just moves LEFT/RIGHT
        # between panels they've already visited this session.
        self._background_pixmap_cache = {}

        # Device test round 62 -- guards against starting a second
        # concurrent decode while one is already running.
        self._background_decode_in_progress = False

        # Device test round 45 -- header text moved back to real,
        # translatable widgets; see _buildSkin()'s own comment. Same
        # bg-before-title-before-active insertion-order convention
        # this project has used since Round 7 (bg/icon already live
        # only in the background image now, but the normal/active
        # text pair still needs the same ordering relative to each
        # other).
        self["artists_title_normal"] = Label(_("Artists"))
        self["artists_title_active"] = Label(_("Artists"))
        self["artists_title_active"].hide()
        self["albums_title_normal"] = Label(_("Albums"))
        self["albums_title_active"] = Label(_("Albums"))
        self["albums_title_active"].hide()
        self["tracks_title_normal"] = Label(_("Tracks"))
        self["tracks_title_active"] = Label(_("Tracks"))
        self["tracks_title_active"].hide()

        self["hint_text_leftright"] = Label(_("LEFT/RIGHT: Panel"))
        self["hint_text_updown"] = Label(_("UP/DOWN: Move"))
        self["hint_text_ok"] = Label(_("OK: Play"))
        self["hint_text_info"] = Label(_("YELLOW: Search"))
        # Round 190: "MENU: Settings" -- menuPressed() now offers
        # Settings directly (see its own round 190 comment), Main
        # Menu is gone.
        self["hint_text_menu"] = Label(_("MENU: Settings"))
        self["hint_text_exit"] = Label(_("EXIT: Back"))

        # Round 134, per direct programmer feedback (see
        # playlistscreen.py's own round 134 comment for the full
        # reasoning): the correct StaticText()/key_red component and
        # naming for round 133's own GREEN/RED playlist add/remove
        # additions. No skin <widget source="key_green".../> entry
        # yet, same well-scoped-follow-up reasoning as the other
        # screens this round.
        self["key_green"] = StaticText(_("Add to Playlist"))
        self["key_red"] = StaticText(_("Remove from Playlist"))

        # Round 192, per direct request: see browserscreen.py's own
        # round 192 comment -- feed system_skin's own new colour-
        # button row. Text matches searchByName()/bluePressed()'s own
        # existing "search"/"update library" help descriptions below.
        self["key_yellow"] = StaticText(_("Search"))
        self["key_blue"] = StaticText(_("Update Library"))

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

        self["status"] = background_tasks.makeHeaderLabel(_("Music Library"))

        background_tasks.watchHeader(self, "status")

        self.onClose.append(lambda: background_tasks.cancelOwner(self))

        self["artists"] = MenuList([])
        self["albums"] = MenuList([])
        self["tracks"] = MenuList([])

        # Device test round 32 -- structured detail card (title +
        # blue-labelled Artist/Album/Genre/Year rows) replacing the
        # old single "info" Label -- see _buildSkin()'s own comment.
        # Device test round 39: "info_bg" removed -- the background
        # image's own info-card box already provides this now.
        self["info_title"] = Label("")
        self["info_artist_label"] = Label("")
        self["info_artist_value"] = Label("")
        self["info_album_label"] = Label("")
        self["info_album_value"] = Label("")
        self["info_genre_label"] = Label("")
        self["info_genre_value"] = Label("")
        self["info_year_label"] = Label("")
        self["info_year_value"] = Label("")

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
            "yellow": self.searchByName,
            # Round 133, per direct request: GREEN adds the selected
            # artist's/album's/track's own tracks to a playlist, RED
            # removes them.
            "green": self.greenPressed,
            "red": self.redPressed,
            # Round 146, per direct request (colour-button audit):
            # BLUE is a direct shortcut to the MENU screen's own
            # existing "Update Library" choice.
            "blue": self.bluePressed,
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
            self.searchByName: _("search by name"),
            self.infoPressed: _("show information about this screen"),
            self.greenPressed: _("add to playlist"),
            self.redPressed: _("remove from playlist"),
            self.bluePressed: _("update library"),
        }

        try:

            helpable_actions = {
                action_name: (handler, help_text_by_handler.get(handler, ""))
                for action_name, handler in actions.items()
            }

            self["actions"] = HelpableActionMap(self, contexts, helpable_actions, -1)

        except Exception as error:

            logger.warning(f"[MusicLibraryScreen] HelpableActionMap unavailable, falling back to plain ActionMap: {error}")

            self["actions"] = ActionMap(contexts, actions, -1)

        # Build 0007, device test round 8 -- a blocking scan/search
        # called synchronously here could let the screen finish
        # opening before anything has actually been indexed, leaving
        # the user looking at an empty screen with no explanation.
        # Same deferred-timer "please wait" pattern
        # RadioBrowserScreen's search already uses.
        self["status"].setText(_("Loading library, please wait..."))

        self._initial_load_timer = eTimer()

        self._initial_load_timer.callback.append(self._performInitialLoad)

        self._initial_load_timer.start(10, True)

        self._initialized = True

        self._log("Ready")

    # ------------------------------------------------------------------

    def _performInitialLoad(self) -> None:

        if library_manager.isScanned():

            self._refreshArtists()

            self._updateFocusIndicator()

            return

        # 1.5.000: the first scan runs in a background thread
        def done(count, error):
            self._refreshArtists()
            self._updateFocusIndicator()

        background_tasks.start(
            _("Scanning library..."),
            lambda stop: library_manager.scan(stop=stop),
            done,
            owner=self,
            key="library_scan",
        )

    # ------------------------------------------------------------------
    # Data refresh
    # ------------------------------------------------------------------

    def _refreshArtists(self) -> None:

        self._artists = library_manager.getArtists()

        self["artists"].setList(self._artists)

        self._refreshAlbums()

    # ------------------------------------------------------------------

    def _refreshAlbums(self) -> None:

        artist = self._selectedArtist()

        self._albums = library_manager.getAlbums(artist=artist)

        self["albums"].setList(self._albums)

        self._refreshTracks()

    # ------------------------------------------------------------------

    def _refreshTracks(self) -> None:

        artist = self._selectedArtist()

        album = self._selectedAlbum()

        self._tracks = library_manager.getTracks(artist=artist, album=album)

        self["tracks"].setList([track["title"] for track in self._tracks])

        self._updateInfoPanel()

    # ------------------------------------------------------------------

    def _selectedArtist(self):

        index = self["artists"].getSelectedIndex()

        if self._artists and 0 <= index < len(self._artists):
            return self._artists[index]

        return None

    # ------------------------------------------------------------------

    def _selectedAlbum(self):

        index = self["albums"].getSelectedIndex()

        if self._albums and 0 <= index < len(self._albums):
            return self._albums[index]

        return None

    # ------------------------------------------------------------------

    def _selectedTrack(self):

        index = self["tracks"].getSelectedIndex()

        if self._tracks and 0 <= index < len(self._tracks):
            return self._tracks[index]

        return None

    # ------------------------------------------------------------------

    def _setInfoFields(self, title: str, artist: str = "", album: str = "", genre: str = "", year: str = "") -> None:
        """
        Device test round 32 -- shared by every _updateInfoPanel()
        branch below. Leaving a field blank ("") simply shows an empty
        label/value pair, which reads fine visually (matches how the
        old single-Label version handled a partial info line).
        """

        self["info_title"].setText(title)

        self["info_artist_label"].setText(f"{_('Artist')}:" if artist else "")
        self["info_artist_value"].setText(artist)

        self["info_album_label"].setText(f"{_('Album')}:" if album else "")
        self["info_album_value"].setText(album)

        self["info_genre_label"].setText(f"{_('Genre')}:" if genre else "")
        self["info_genre_value"].setText(genre)

        self["info_year_label"].setText(f"{_('Year')}:" if year else "")
        self["info_year_value"].setText(year)

    # ------------------------------------------------------------------

    def _updateInfoPanel(self) -> None:

        if not library_manager.getTrackCount():

            self._setInfoFields(
                _("No music library available.\n\nUse Library Update from the menu\nafter adding music files.")
            )

            return

        track = self._selectedTrack()

        if track is not None:

            self._setInfoFields(
                track["title"],
                artist=track["artist"],
                album=track["album"],
                genre=track["genre"],
                year=str(track["year"]),
            )

            return

        album = self._selectedAlbum()

        if album is not None:

            track_count = len(library_manager.getTracks(artist=self._selectedArtist(), album=album))

            self._setInfoFields(album, album=f"{track_count} {_('track(s)')}")

            return

        artist = self._selectedArtist()

        if artist is not None:

            album_count = len(library_manager.getAlbums(artist=artist))

            self._setInfoFields(artist, artist=f"{album_count} {_('album(s)')}")

            return

        self._setInfoFields("")

    # ------------------------------------------------------------------
    # Panel navigation (mirrors RADIOBROWSER_SCREEN_SPEC.md
    # "Navigation")
    # ------------------------------------------------------------------

    def focusPrevious(self) -> None:

        logger.verbose("[MusicLibrary] LEFT pressed.")

        index = (PANELS.index(self._focus) - 1) % len(PANELS)

        self._focus = PANELS[index]

        # Round 217: see __init__'s own comment / RadioBrowserScreen's
        # own round 217 for the full finding.
        self._setRealFocus(self._focus)

        self._updateFocusIndicator()

    # ------------------------------------------------------------------

    def focusNext(self) -> None:

        logger.verbose("[MusicLibrary] RIGHT pressed.")

        index = (PANELS.index(self._focus) + 1) % len(PANELS)

        self._focus = PANELS[index]

        # Round 217: see focusPrevious()'s own comment.
        self._setRealFocus(self._focus)

        self._updateFocusIndicator()

    # ------------------------------------------------------------------

    def _setRealFocus(self, panel_name: str) -> None:
        """
        Round 217: see RadioBrowserScreen's own identical helper for
        the full reasoning. Wrapped in try/except and never raises.
        """

        try:
            self.setFocus(self[panel_name])

        except Exception as error:

            logger.verbose(f"[MusicLibrary] _setRealFocus({panel_name}) failed: {error}")

    # ------------------------------------------------------------------

    def _updateFocusIndicator(self) -> None:
        """
        Build 0010, device test round 7 -- user request: "Ylhäällä
        voisi lukea mikä ikkuna on kyseessä." Previously showed the
        active panel's own name here (Artists/Albums/Tracks), now
        redundant with the column-header highlighting itself (Round
        6/9) -- shows this screen's own name instead, reusing the
        exact "Music Library" string MainMenu's own entry already
        uses for consistency.
        """

        self["status"].setText(_("Music Library"))

        self._updateColumnHighlighting()

    # ------------------------------------------------------------------

    def _updateColumnHighlighting(self) -> None:
        """
        Device test round 39 -- the active/inactive column-header
        BACKGROUND colouring lives in one of three pre-rendered
        background images (resources/backgrounds/
        musiclibrary_{focus}_active.png), swapped here instead of
        toggling individual bg widgets. See _decodeBackgroundImage()'s
        own docstring for the actual ePicLoad mechanics and caching.

        Device test round 45 -- the header TEXT itself moved back out
        of those images into real widgets (translatable), so still
        needs the normal/active hide()/show() toggle here, the same
        mechanism this project has used since Round 34.
        """

        self._decodeBackgroundImage(self._focus)

        for panel_name in PANELS:

            is_active = panel_name == self._focus

            try:
                self[f"{panel_name}_title_normal"].hide() if is_active else self[f"{panel_name}_title_normal"].show()

                self[f"{panel_name}_title_active"].show() if is_active else self[f"{panel_name}_title_active"].hide()

            except Exception as error:

                logger.verbose(f"[MusicLibrary] Unable to set column title visibility: {error}")

    # ------------------------------------------------------------------
    # Background image (device test round 39 -- see _buildSkin()'s own
    # docstring and rounds 36-38's dedicated experiment confirming
    # ePicLoad, not a static Pixmap, is the correct mechanism here)
    # ------------------------------------------------------------------

    def _decodeBackgroundImage(self, focus_state: str) -> None:
        """
        Starts an async decode of the background image matching
        `focus_state` ("artists"/"albums"/"tracks") from this screen's
        own resolved skin variant/resolution tier (self._skin_variant,
        set once in _buildSkin(); tier resolved fresh here from
        self._screen_width since it's a cheap, pure function of a
        value that's also fixed for the screen's lifetime), or applies
        it instantly from cache if this exact state has already been
        decoded once this session -- LEFT/RIGHT between panels the
        user has already visited doesn't need to re-run ePicLoad's own
        decode every time. Mirrors mainscreen.py's own
        _decodeCoverArt() pattern (same widget-not-ready retry via a
        one-shot eTimer, same setPara() tuple shape/scale_mode), the
        one already confirmed working on real hardware in this
        project, rather than anything new/unverified.
        """

        if focus_state in self._background_pixmap_cache:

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

            logger.verbose("[MusicLibrary] background widget not ready yet, retrying shortly.")

            retry_timer = eTimer()

            retry_timer.callback.append(lambda: self._decodeBackgroundImage(focus_state))

            retry_timer.start(100, True)

            self._pending_background_retry_timer = retry_timer

            return

        image_path = resolve_skin_asset_path(
            self._skin_variant,
            _resolveResolutionTier(self._screen_width),
            f"musiclibrary_{focus_state}_active.png",
        )

        # Remember which state this in-flight decode is for -- ePicLoad
        # only has one PictureData callback, so if the user changes
        # focus again before this decode finishes, the callback needs
        # to know which state to cache the result under.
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

            logger.verbose(f"[MusicLibrary] Unable to decode background image {image_path}: {error}")

    # ------------------------------------------------------------------

    def _onBackgroundImageDecoded(self, picture_info=None) -> None:

        # Device test round 62 -- cleared in a finally below so every
        # branch (including early returns) reliably clears it once
        # the decode has genuinely finished.
        try:
            pixmap = self._background_picload.getData()

            if pixmap is None:
                return

            focus_state = getattr(self, "_pending_background_focus_state", self._focus)

            self._background_pixmap_cache[focus_state] = pixmap

            # The user may have moved focus again while this decode
            # was still in flight -- only actually apply the result if
            # it's still the state currently wanted.
            if focus_state != self._focus:
                return

            self["background"].instance.setPixmap(pixmap)

            self["background"].show()

        except Exception as error:

            logger.verbose(f"[MusicLibrary] Unable to apply decoded background image: {error}")

        finally:

            self._background_decode_in_progress = False

    # ------------------------------------------------------------------

    def moveUp(self) -> None:

        logger.verbose("[MusicLibrary] UP pressed.")

        self[self._focus].up()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def moveDown(self) -> None:

        logger.verbose("[MusicLibrary] DOWN pressed.")

        self[self._focus].down()

        self._onSelectionChanged()

    # ------------------------------------------------------------------

    def pageUp(self) -> None:
        """
        CH+ -- jump PAGE_STEP entries up in the focused panel.

        Round 225: port of RadioBrowserScreen's own round 215/218/220/
        222/223 mechanism -- see PAGE_JUMP_RELEASE_MS's own comment
        above for the full reasoning. Pins the page-jump to whichever
        panel was focused when the burst started, and (when that
        panel isn't "artists" itself) arms the drift-correction timer/
        watch to keep "artists" from silently stealing the rest of a
        held key's repeat events.
        """

        fresh_lock = self._page_jump_start_focus is None

        if fresh_lock:

            self._page_jump_start_focus = self._focus

        panel = self._page_jump_start_focus

        logger.verbose("[MusicLibrary] CH+ pressed. focus=%s", panel)

        self._logPanelIndices("CH+ before")

        steps = min(PAGE_STEP, self[panel].getSelectedIndex())

        for _step in range(steps):
            self[panel].up()

        self._logPanelIndices("CH+ after up()")

        if fresh_lock and panel != "artists":

            self._armArtistsDriftWatch("up")

            self._armArtistsDriftTimer()

            self._page_jump_release_timer.start(DRIFT_WATCHDOG_INITIAL_MS, True)

        else:

            self._page_jump_release_timer.start(PAGE_JUMP_RELEASE_MS, True)

        self._onSelectionChanged()

        self._logPanelIndices("CH+ after _onSelectionChanged()")

    # ------------------------------------------------------------------

    def pageDown(self) -> None:
        """
        CH- -- see pageUp()'s own comment.
        """

        fresh_lock = self._page_jump_start_focus is None

        if fresh_lock:

            self._page_jump_start_focus = self._focus

        panel = self._page_jump_start_focus

        logger.verbose("[MusicLibrary] CH- pressed. focus=%s", panel)

        self._logPanelIndices("CH- before")

        entries = self[panel].list or []

        steps = min(PAGE_STEP, max(0, len(entries) - 1 - self[panel].getSelectedIndex()))

        for _step in range(steps):
            self[panel].down()

        if fresh_lock and panel != "artists":

            self._armArtistsDriftWatch("down")

            self._armArtistsDriftTimer()

        self._logPanelIndices("CH- after down()")

        if fresh_lock and panel != "artists":

            self._page_jump_release_timer.start(DRIFT_WATCHDOG_INITIAL_MS, True)

        else:

            self._page_jump_release_timer.start(PAGE_JUMP_RELEASE_MS, True)

        self._onSelectionChanged()

        self._logPanelIndices("CH- after _onSelectionChanged()")

    # ------------------------------------------------------------------

    def _logPanelIndices(self, label: str) -> None:
        """
        Round 225: port of RadioBrowserScreen's own round 216
        diagnostic helper -- logs every panel's own current
        getSelectedIndex() in one line. Never raises.
        """

        try:
            indices = {name: self[name].getSelectedIndex() for name in PANELS}

        except Exception as error:

            logger.verbose(f"[MusicLibrary] {label}: unable to read panel indices ({error}).")

            return

        logger.verbose(
            f"[MusicLibrary] {label}: artists={indices['artists']} "
            f"albums={indices['albums']} tracks={indices['tracks']}"
        )

    # ------------------------------------------------------------------

    def _clearPageJumpFocus(self) -> None:
        """
        Round 225: port of RadioBrowserScreen's own round 215/218/222/
        223 release handler -- see _clearPageJumpFocus()'s own comment
        there for the full reasoning.
        """

        self._page_jump_start_focus = None

        self._artists_drift_timer.stop()

        self._artists_drift_baseline = None

        if self._artists_nudge_direction:

            steps = abs(self._artists_nudge_direction)

            if self._artists_nudge_direction < 0:

                for _step in range(steps):

                    self["artists"].down()

            else:

                for _step in range(steps):

                    self["artists"].up()

            self._artists_nudge_direction = 0

            self._onSelectionChanged()

    # ------------------------------------------------------------------

    def _armArtistsDriftWatch(self, direction: str) -> None:
        """
        Round 225: port of RadioBrowserScreen's own round 222/223
        boundary nudge -- see _armStationsDriftWatch()'s own comment
        there for the full reasoning. Nudges "artists" off a boundary
        it's already sitting on (in the opposite direction from the
        held key) so the native drift mechanism has room to register
        a full page-jump, rather than silently doing nothing.
        """

        entries = self["artists"].list or []

        nudge = 0

        if entries:

            current = self["artists"].getSelectedIndex()

            if direction == "down" and current >= len(entries) - 1:

                steps = min(PAGE_STEP, current)

                for _step in range(steps):

                    self["artists"].up()

                actual_steps = current - self["artists"].getSelectedIndex()

                if actual_steps:

                    nudge = -actual_steps

            elif direction == "up" and current <= 0:

                steps = min(PAGE_STEP, max(0, len(entries) - 1 - current))

                for _step in range(steps):

                    self["artists"].down()

                actual_steps = self["artists"].getSelectedIndex() - current

                if actual_steps:

                    nudge = actual_steps

        self._artists_nudge_direction = nudge

        self._artists_drift_baseline = self["artists"].getSelectedIndex()

    # ------------------------------------------------------------------

    def _armArtistsDriftTimer(self) -> None:
        """
        Round 225: port of RadioBrowserScreen's own round 219
        diagnostic helper.
        """

        try:
            self._artists_drift_timer.start(DRIFT_CORRECTION_INTERVAL_MS, False)

            logger.verbose(
                f"[MusicLibrary] Drift timer armed (interval={DRIFT_CORRECTION_INTERVAL_MS}ms, "
                f"baseline={self._artists_drift_baseline})."
            )

        except Exception as error:

            logger.verbose(f"[MusicLibrary] Drift timer failed to arm: {error}")

    # ------------------------------------------------------------------

    def _correctArtistsDrift(self) -> None:
        """
        Round 225: port of RadioBrowserScreen's own round 218/219
        drift-correction tick -- see _correctStationsDrift()'s own
        comment there for the full reasoning.
        """

        try:

            self._correctArtistsDriftImpl()

        except Exception as error:

            logger.verbose(f"[MusicLibrary] _correctArtistsDrift tick raised: {error}")

    # ------------------------------------------------------------------

    def _correctArtistsDriftImpl(self) -> None:

        panel = self._page_jump_start_focus

        logger.verbose(
            f"[MusicLibrary] drift tick: panel={panel} "
            f"artists={self['artists'].getSelectedIndex()} "
            f"baseline={self._artists_drift_baseline}"
        )

        if panel is None or panel == "artists":

            self._artists_drift_timer.stop()

            self._artists_drift_baseline = None

            return

        if self._artists_drift_baseline is None:

            self._artists_drift_baseline = self["artists"].getSelectedIndex()

            return

        current = self["artists"].getSelectedIndex()

        delta = current - self._artists_drift_baseline

        if delta == 0:

            return

        logger.verbose(
            f"[MusicLibrary] Artists drifted by {delta} while locked to "
            f"{panel} -- redirecting."
        )

        if delta > 0:

            for _step in range(delta):

                self["artists"].up()

        else:

            for _step in range(-delta):

                self["artists"].down()

        entries = self[panel].list or []

        if delta > 0:

            steps = min(delta, max(0, len(entries) - 1 - self[panel].getSelectedIndex()))

            for _step in range(steps):

                self[panel].down()

        else:

            steps = min(-delta, self[panel].getSelectedIndex())

            for _step in range(steps):

                self[panel].up()

        self._artists_drift_baseline = self["artists"].getSelectedIndex()

        self._page_jump_release_timer.start(PAGE_JUMP_RELEASE_MS, True)

        self._onSelectionChanged()

        self._logPanelIndices("drift-corrected")

    # ------------------------------------------------------------------

    def _onSelectionChanged(self) -> None:

        if self._focus == "artists":

            self._refreshAlbums()

        elif self._focus == "albums":

            self._refreshTracks()

        else:

            self._updateInfoPanel()

    # ------------------------------------------------------------------
    # Playback (MUSICLIBRARY_SCREEN_SPEC.md "Playback")
    # ------------------------------------------------------------------

    def okPressed(self) -> None:

        logger.verbose("[MusicLibrary] OK pressed.")

        if not library_manager.getTrackCount():
            return

        if self._focus == "tracks":

            track = self._selectedTrack()

            if track is None:
                return

            queue = library_manager.createQueue(tracks=self._tracks)

            start_index = self._tracks.index(track)

        elif self._focus == "albums":

            album = self._selectedAlbum()

            if album is None:
                return

            queue = library_manager.createQueue(artist=self._selectedArtist(), album=album)

            start_index = 0

        else:

            artist = self._selectedArtist()

            if artist is None:
                return

            queue = library_manager.createQueue(artist=artist)

            start_index = 0

        if not queue:
            return

        if self._playback is not None and self._playback.playQueue(queue, start_index):

            self._close("played")

    # ------------------------------------------------------------------
    # Search (MUSICLIBRARY_SCREEN_SPEC.md "Search")
    # ------------------------------------------------------------------

    def searchByName(self) -> None:

        logger.verbose("[MusicLibrary] INFO pressed.")

        self.session.openWithCallback(
            self._searchNameEntered,
            VirtualKeyBoard,
            title=_("Search the music library"),
            text=self._search_query,
        )

    # ------------------------------------------------------------------

    def _searchNameEntered(self, text) -> None:

        if text is None:
            return

        self._search_query = text

        results = library_manager.search(text)

        self._tracks = results

        self["tracks"].setList([track["title"] for track in results])

        self._focus = "tracks"

        # Round 217: see focusPrevious()'s own comment -- this is a
        # second place self._focus changes outside focusPrevious()/
        # focusNext(), so it needs the same real-focus transfer.
        self._setRealFocus(self._focus)

        self["status"].setText(_("Search: {0} ({1} results)").format(text, len(results)))

        self._updateInfoPanel()

    # ------------------------------------------------------------------
    # Menu (Library functions)
    # ------------------------------------------------------------------

    def menuPressed(self) -> None:
        """
        Round 190, per direct request (Main Menu removed entirely --
        see mainscreen.py's own round 190 comment on menuPressed()):
        the "Main Menu" entry in this screen's own small MENU choice
        list is replaced by "Settings", opening SettingsScreen
        directly rather than Main Menu -- the "Update Library" entry
        (this screen's own genuinely distinct function, unrelated to
        Main Menu) is unchanged. The old "mainmenu" branch's own
        _mainMenuCallback() below closed this screen with
        ("open_menu", action_id), but this screen's caller,
        mainscreen.py's _mediaScreenClosed(), never actually
        recognised that shape (it only checks for "played"/("played",
        name)) -- confirmed by reading it directly this round, so
        that path never worked in the first place; that dead
        _mainMenuCallback() is removed entirely along with it. Opening
        SettingsScreen directly here, the same as every other screen
        now does, is both what was actually requested and a genuine
        fix over the old, silently-broken behaviour.
        """

        logger.verbose("[MusicLibrary] MENU pressed.")

        choices = [
            (_("Update Library"), "update"),
            (_("Settings"), "settings"),
        ]

        self.session.openWithCallback(self._menuChoiceMade, ChoiceBox, title=_("Music Library"), list=choices)

    # ------------------------------------------------------------------

    def _menuChoiceMade(self, choice) -> None:

        if choice is None:
            return

        action = choice[1]

        if action == "update":

            self["status"].setText(_("Loading library, please wait..."))

            self._initial_load_timer = eTimer()

            self._initial_load_timer.callback.append(self._performRescan)

            self._initial_load_timer.start(10, True)

        elif action == "settings":

            from .settingsscreen import SettingsScreen

            self.session.open(SettingsScreen)

    # ------------------------------------------------------------------

    def _performRescan(self) -> None:

        def done(count, error):
            self._refreshArtists()
            self._updateFocusIndicator()
            self._log(f"Library rescanned: {count} track(s).")

        background_tasks.start(
            _("Scanning library..."),
            lambda stop: library_manager.scan(stop=stop),
            done,
            owner=self,
            key="library_scan",
        )

    # ------------------------------------------------------------------
    # Help (Build 0008)
    # ------------------------------------------------------------------

    def _tracksForCurrentFocus(self):
        """
        Round 133: resolves what GREEN/RED should act on for whichever
        column is currently focused -- a single track's own path
        (Tracks column) or every track under the selected artist/
        album (Albums/Artists columns, via library_manager.getTracks()).
        Returns a list of file paths (empty if nothing meaningful is
        selected), so both greenPressed()/redPressed() can share one
        resolution step regardless of column.
        """

        if self._focus == "tracks":

            track = self._selectedTrack()

            return [track["path"]] if track else []

        if self._focus == "albums":

            album = self._selectedAlbum()

            artist = self._selectedArtist()

            if album is None:

                return []

            return [t["path"] for t in library_manager.getTracks(artist=artist, album=album)]

        artist = self._selectedArtist()

        if artist is None:

            return []

        return [t["path"] for t in library_manager.getTracks(artist=artist)]

    # ------------------------------------------------------------------

    def greenPressed(self) -> None:
        """
        Round 133, per direct request ("musiikkikirjasto(esittäjä,
        albumi ja kappale)... vihreä lisää soittolistaan"): adds every
        track resolved by _tracksForCurrentFocus() to the current/
        target playlist, prompting for one first if none is set yet.
        """

        paths = self._tracksForCurrentFocus()

        if not paths:

            return

        self._requireCurrentPlaylist(lambda name: self._afterPlaylistAdd(name, paths))

    # ------------------------------------------------------------------

    def _afterPlaylistAdd(self, playlist_name: str, paths) -> None:

        added = sum(1 for path in paths if playlist_manager.addTrack(playlist_name, path))

        if added <= 0:

            box_type = MessageBox.TYPE_ERROR if playlist_manager.getLastSaveError() else MessageBox.TYPE_INFO

            message = (
                _("Save failed: %s") % playlist_manager.getLastSaveError()
                if playlist_manager.getLastSaveError()
                else _("Could not add to playlist.")
            )

            self.session.open(MessageBox, message, box_type, timeout=3)

        elif added == 1:

            self.session.open(
                MessageBox,
                _("Added to playlist: %s") % playlist_name,
                MessageBox.TYPE_INFO,
                timeout=3,
            )

        else:

            self.session.open(
                MessageBox,
                _("Added %d tracks to playlist: %s") % (added, playlist_name),
                MessageBox.TYPE_INFO,
                timeout=3,
            )

    # ------------------------------------------------------------------

    def redPressed(self) -> None:
        """
        Round 133, per direct request: removes every track resolved by
        _tracksForCurrentFocus() from the current/target playlist --
        the inverse of greenPressed() above, targeting the exact same
        playlist concept.
        """

        paths = self._tracksForCurrentFocus()

        if not paths:

            return

        self._requireCurrentPlaylist(lambda name: self._afterPlaylistRemove(name, paths))

    # ------------------------------------------------------------------

    def bluePressed(self) -> None:
        """
        Round 146, per direct request (colour-button audit): direct
        shortcut to the MENU screen's own existing "Update Library"
        choice (_menuChoiceMade()) -- previously reachable only via
        MENU -> Update Library, two steps for a common action.
        """

        self["status"].setText(_("Loading library, please wait..."))

        self._initial_load_timer = eTimer()

        self._initial_load_timer.callback.append(self._performRescan)

        self._initial_load_timer.start(10, True)

    # ------------------------------------------------------------------

    def _afterPlaylistRemove(self, playlist_name: str, paths) -> None:

        removed = sum(1 for path in paths if playlist_manager.removeTrackByPath(playlist_name, path))

        if removed <= 0:

            message = _("Not found in playlist: %s") % playlist_name

        elif removed == 1:

            message = _("Removed from playlist: %s") % playlist_name

        else:

            message = _("Removed %d tracks from playlist: %s") % (removed, playlist_name)

        self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=3)

    # ------------------------------------------------------------------

    def _requireCurrentPlaylist(self, callback) -> None:
        """
        Round 133: this screen's own equivalent of MainScreen's own
        _requireCurrentPlaylist() (round 133) -- see that method's own
        docstring for the full reasoning; identical here.
        """

        if self._current_playlist_name:

            callback(self._current_playlist_name)

            return

        names = playlist_manager.getPlaylistNames()

        choices = [(name, name) for name in names]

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
        Round 139 -- renamed from helpPressed(); opens GuideScreen
        with MusicLibraryScreen's own context-sensitive information
        document.
        """

        logger.verbose("[MusicLibrary] INFO pressed.")

        title, content = guide_manager.getGuide("musiclibraryscreen")

        self.session.open(GuideScreen, title, content)

    # ------------------------------------------------------------------
    # Exit
    # ------------------------------------------------------------------

    def exitPressed(self) -> None:

        logger.verbose("[MusicLibrary] EXIT pressed.")

        self._close(None)

    # ------------------------------------------------------------------

    def _close(self, result=None) -> None:

        self._log("Closing")

        self._log("Closed")

        self.close(result)
