# ==============================================================================
#
# MediaPlayer3
#
# File        : equalizerscreen.py
#
# Description : 10-band equalizer editor (1.6.000). Opened from Settings -> "Equalizer settings".
#               LEFT/RIGHT changes the selected value (heard immediately while a track plays),
#               UP/DOWN selects the band, the first row picks a preset, RED resets to flat,
#               GREEN saves the gains as the "Custom (saved)" preset, OK / EXIT saves and closes.
#
# License     : GPL-3.0-or-later
#
# ==============================================================================

from __future__ import annotations

from Components.ActionMap import ActionMap
from Components.config import ConfigSelection, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

from . import equalizer
from .config import cfg, config_manager
from .localization import _
from .logger import logger
from .skin import skin_manager, to_opaque_skin_color


class EqualizerScreen(Screen, ConfigListScreen):

    WIDTH = 900
    HEIGHT = 620

    def __init__(self, session):

        from .settingsscreen import SETTINGS_SKIN_PALETTES, _resolveSettingsSkinVariant

        palette = SETTINGS_SKIN_PALETTES[_resolveSettingsSkinVariant()]

        panel = to_opaque_skin_color(palette["panel_background_color"])
        list_bg = to_opaque_skin_color(palette["list_background_color"])
        text = palette["panel_text_color"]
        hint = palette["hint_fg"]
        font = skin_manager.getFont("Regular")

        self.skin = f"""
        <screen name="MediaPlayer3Equalizer" position="center,center" size="{self.WIDTH},{self.HEIGHT}"
                title="{_('Equalizer')}" backgroundColor="{panel}" flags="wfNoBorder">
            <widget name="title" position="30,16" size="{self.WIDTH - 60},44" font="{font};32"
                    foregroundColor="{palette['header_fg']}" backgroundColor="{panel}" transparent="1"/>
            <widget name="config" position="30,70" size="{self.WIDTH - 60},440"
                    font="{font};26" itemHeight="38"
                    backgroundColor="{list_bg}" foregroundColor="{text}"
                    backgroundColorSelected="{palette['selected_row_bg']}"
                    foregroundColorSelected="{palette['selected_row_fg']}"
                    scrollbarMode="showNever"/>
            <widget name="hint" position="30,524" size="{self.WIDTH - 60},80" font="{font};22"
                    foregroundColor="{hint}" backgroundColor="{panel}" transparent="1" valign="center"/>
        </screen>
        """

        Screen.__init__(self, session)

        self.session = session

        self["title"] = Label(_("Equalizer"))
        self["hint"] = Label(
            _("UP/DOWN: select   LEFT/RIGHT: change (dB)   RED: reset to flat   GREEN: save as preset   OK/EXIT: close")
        )

        self._preset_element = ConfigSelection(choices=self._presetChoices(), default=equalizer.matchingPreset())

        entries = [getConfigListEntry(_("Preset"), self._preset_element)]

        # ConfigInteger does not step with LEFT/RIGHT on every image, so each band is a ConfigSelection of
        # "-12 dB" ... "+12 dB" that is copied to the real (integer) setting on every change.
        self._band_elements = []

        for index, label in enumerate(equalizer.BAND_LABELS):

            element = ConfigSelection(
                choices=[(str(gain), f"{gain:+d} dB") for gain in range(equalizer.GAIN_MIN, equalizer.GAIN_MAX + 1)],
                default=str(int(getattr(cfg.equalizer.bands, f"band{index}").value)),
            )

            self._band_elements.append(element)

            entries.append(getConfigListEntry(label, element))

        ConfigListScreen.__init__(self, entries, session=session)

        self["eqactions"] = ActionMap(
            ["ColorActions", "OkCancelActions", "DirectionActions"],
            {
                "up": self.keyUp,
                "down": self.keyDown,
                "red": self._resetFlat,
                "green": self._savePreset,
                "ok": self._saveAndClose,
                "cancel": self._saveAndClose,
            },
            -2,
        )

    # ------------------------------------------------------------------

    @staticmethod
    def _presetChoices():

        choices = [
            ("flat", _("Flat")),
            ("bass", _("Bass boost")),
            ("treble", _("Treble boost")),
            ("vocal", _("Vocal")),
            ("rock", _("Rock")),
            ("pop", _("Pop")),
            ("jazz", _("Jazz")),
            ("classical", _("Classical")),
            ("loudness", _("Loudness")),
            ("custom", _("Custom")),
        ]

        if equalizer.savedGains() is not None:
            choices.append(("saved", _("Custom (saved)")))

        return choices

    def _savePreset(self) -> None:
        """GREEN: store the current gains as the "Custom (saved)" preset and select it."""

        equalizer.saveCurrentAsPreset()

        try:
            self._preset_element.setChoices(self._presetChoices(), default="saved")

        except Exception as error:

            logger.info("[Equalizer] setChoices failed: %s", error)

        self._preset_element.value = "saved"

        cfg.equalizer.preset.value = "saved"

        config_manager.save()

        self._refresh()

        self.session.open(MessageBox, _("Saved as the preset \"Custom (saved)\"."), MessageBox.TYPE_INFO, timeout=2)

    def _refresh(self) -> None:

        try:
            self["config"].invalidate(self["config"].getCurrent())

            self["config"].l.invalidate()

        except Exception as error:

            logger.info("[Equalizer] list refresh failed: %s", error)

    def _afterKey(self) -> None:

        row = self["config"].getCurrentIndex()

        logger.info("[Equalizer] value changed on row %s", row)

        if row == 0:

            equalizer.applyPreset(self._preset_element.value)

            self._syncElements()

        elif 1 <= row <= len(self._band_elements):

            getattr(cfg.equalizer.bands, f"band{row - 1}").value = int(self._band_elements[row - 1].value)

            equalizer.applyToEngine()

            self._preset_element.value = equalizer.matchingPreset()

        self._refresh()

    def keyUp(self) -> None:

        self["config"].instance.moveSelection(self["config"].instance.moveUp)

    def keyDown(self) -> None:

        self["config"].instance.moveSelection(self["config"].instance.moveDown)

    def keyLeft(self) -> None:

        ConfigListScreen.keyLeft(self)

        self._afterKey()

    def keyRight(self) -> None:

        ConfigListScreen.keyRight(self)

        self._afterKey()

    def keyNumberGlobal(self, number) -> None:

        return  # gains are changed with LEFT/RIGHT only

    def keyOK(self) -> None:

        self._saveAndClose()

    def _syncElements(self) -> None:
        """Copy the configured gains to the visible band rows."""

        for index, element in enumerate(self._band_elements):

            element.value = str(int(getattr(cfg.equalizer.bands, f"band{index}").value))

    def _resetFlat(self) -> None:

        equalizer.applyPreset("flat")

        self._syncElements()

        self._preset_element.value = "flat"

        self._refresh()

    def _saveAndClose(self) -> None:

        cfg.equalizer.preset.value = self._preset_element.value

        config_manager.save()

        self.close()
