# MediaPlayer3

# Changelog

All notable changes to this project will be documented in this file.

The format is based on the principles of "Keep a Changelog",
adapted for the MediaPlayer3 project.

---

# Version Format

Version

Major.Minor.Patch

Example

0.4.0-dev

Each development version is associated with an internal Build number.

Example

Version

0.4.0-dev

Build

0004

Starting from 1.0.0 (2026-09-04), the Patch component is zero-padded
to three digits and incremented by one for every package built and
delivered, public release or not -- 1.0.0 is followed by 1.0.001,
then 1.0.002, and so on. The internal Build number above is unrelated
and keeps its own, much coarser numbering (one per development cycle,
not one per delivered package).

---

# Change Categories

Added

New functionality.

Changed

Changes to existing behaviour.

Fixed

Bug fixes.

Removed

Removed functionality.

Deprecated

Features scheduled for removal.

Known Issues

Known limitations.

---

# Build 0004

Version

0.4.0-dev

Status

Implemented (pending device testing on OpenViX 6.8 / OpenATV)

## Added

- MainScreen architecture
- BrowserScreen architecture
- SettingsScreen architecture
- PlaybackInfoScreen architecture
- DeveloperScreen architecture
- Shared Main Menu architecture
- ConfigurationManager architecture
- Screen navigation architecture
- Improved module separation
- Platform abstraction layer

## Changed

- Browser is no longer the application's primary screen.
- MainScreen becomes the application's primary interface.
- Configuration module renamed to config.py.
- Improved Controller responsibilities.
- Standardized module lifecycle logging across every Screen, Controller
  and Core module to the five-stage Created / Initializing / Ready /
  Closing / Closed sequence defined in LOGGER_SPEC.md section 5.
- PVR key now also opens BrowserScreen from MainScreen (in addition to
  OK), and also returns from BrowserScreen to MainScreen.
- BrowserScreen now logs "Enter directory" / "Found" / "Selected" /
  "Starting playback" blocks, matching docs/log_example1.txt. These
  are written only when Developer Mode is VERBOSE.
- Centralized every environment-variable Enigma2 API decision into
  compatibility.py: Components.FileList.FileList construction now
  goes through compatibility.createFileList(), which tries a richer
  parameter set and falls back progressively on TypeError, instead of
  BrowserScreen hardcoding one fixed parameter set. The PVR remote
  key's candidate ActionMap action names are now defined once, in
  compatibility.PVR_KEY_ACTIONS / getPvrKeyActionNames(), instead of
  being duplicated in mainscreen.py and browserscreen.py.

## Fixed

- Improved playback architecture.
- Improved screen separation.
- Improved controller abstraction.
- Reduced platform-specific dependencies.
- BrowserScreen no longer passes unsupported keyword arguments
  (`showMountpoints`, `hideExtensionsInFilelist`) to FileList(),
  which crashed BrowserScreen on startup on device.
- Fixed a real device bug where a subdirectory (e.g. "flac") reached
  via the configured startup directory was misclassified as a file
  and playback was attempted on it instead of opening it. Caused by
  FileList's directory argument lacking a trailing "/"; see
  paths.ensure_trailing_slash().

## Removed

None.

## Deprecated

None.

## Known Issues

- OpenATV compatibility testing pending.
- Additional playback formats planned for future builds.
- Album artwork not yet implemented.
- Lyrics support planned for a future version.

---

# Build 0005

Version

0.5.0-dev

Status

Tested on a real OpenViX 6.8 device across multiple rounds; all
reported issues fixed and re-verified. OpenATV testing pending.

## Added

- Playback Queue: BrowserScreen builds an ordered queue of supported
  media files from the current directory and hands it to
  PlaybackController.playQueue(); PlaybackController owns navigation
  within it from that point on and no longer depends on BrowserScreen
  (PLAYBACK_QUEUE_SPEC.md, new in this build).
- Previous / Next Track navigation, forwarded from MainScreen's remote
  control handling to PlaybackController.nextTrack()/previousTrack().
- Automatic Next Track: when "Automatically play next track" is
  enabled, PlaybackController advances to and plays the next queue
  item when the current track ends; otherwise playback stops normally.
- Graphical progress bar, elapsed time, remaining time and queue
  position display on MainScreen, refreshed once per second by an
  eTimer while playback is active.
- Real elapsed/duration values: compatibility.getPlaybackPosition()
  and ServiceController.getPlaybackPosition() (previously always
  returned None/"Unknown").
- Playback Statistics on DeveloperScreen's Runtime Status page: queue
  position/size, remaining time, codec, sample rate, bitrate, channels
  via the new compatibility.getStreamInfo().
- User Interface settings category: Show progress bar / elapsed time /
  remaining time / playback state -- MainScreen presentation toggles,
  applied immediately on return from SettingsScreen.
- "Automatically play next track" setting is now active (previously
  stored but unused).
- Seeking within the current track: FASTFORWARD/REWIND (30s step) and
  LEFT/RIGHT (10s step), via PlaybackController.seekForward()/
  seekBackward() -> ServiceController.seekRelative() ->
  compatibility.seekRelative(). Requested after a real device test
  showed these keys had no effect at all (device test round 2).
- Cover art: MainScreen now shows cover.jpg/cover.png/folder.jpg/
  folder.png from the current track's directory, when present, as a
  full-window background (behind all text), decoded and scaled to fit
  via ePicLoad. Plain Enigma2 graphics APIs, unrelated to the
  GStreamer playback backend or to ServiceApp (a playback backend,
  not a graphics component).
- Total track duration is now shown before the "Track N / M" text on
  MainScreen, per user feedback.

## Changed

- PlaybackController's public interface extended with setQueue(),
  playQueue(), nextTrack(), previousTrack(), hasNext(), hasPrevious(),
  getCurrentTrack(), getQueueSize(), getQueuePosition(),
  getStreamInfo() and tick(), per PLAYBACK_CONTROLLER_SPEC.md v0.5.
- PlaybackController still never talks to compatibility.py or Enigma2
  directly -- all new playback-position/stream-info queries go through
  ServiceController, which delegates to compatibility.py, preserving
  the Build 0004 layering.
- MainScreen's skin reorganised to fit the new progress bar,
  elapsed/remaining time and queue position widgets.

## Fixed

- _playIndex() (Previous/Next Track) no longer commits a new queue
  position before confirming the corresponding play() call actually
  succeeded, so getQueuePosition() can never point at a track that
  getCurrentTrack() disagrees with.
- Fixed a real device bug where elapsed/total time always showed
  "Unknown": this OpenViX device's iSeekableService.seek() returns a
  *list* `[error_code, pts]`, not a tuple -- compatibility.py's
  `_ptsToSeconds()` only recognised the tuple form. Now accepts both.
- Fixed a real device bug where Previous/Next Track keys had no
  effect at all: the physical track-skip buttons on this remote did
  not fire either "next" or "previous" in any included ActionMap
  context. Added "nextBouquet"/"prevBouquet" (Enigma2 core keymap.xml's
  actual action names for KEY_NEXT/KEY_PREVIOUS) as further
  candidates, via compatibility.getNextTrackKeyActionNames() /
  getPreviousTrackKeyActionNames() -- same pattern as the Build 0004
  PVR key fix.
- Fixed a real device bug where selecting any track in BrowserScreen
  always played the first track in the directory: the Playback Queue
  was matching the selected file by exact full-path string equality,
  which never matched FileList's reported path on this device. Queue
  matching now compares basenames instead.
- Fixed a real device bug where tracks ended audibly a couple of
  seconds early: tick()'s "track finished" check used
  `elapsed >= duration - 1`, but elapsed/duration are already
  floor-truncated to whole seconds, so the extra margin triggered
  Auto Next while real audio was still playing (confirmed on device:
  elapsed=199, duration=200 fired the check). Now `elapsed >= duration`.
- Fixed a real device bug where the cover art background was hidden
  behind each text row's own opaque Label background, and the box's
  native background showed through everywhere else: MainScreen's skin
  now sets transparent="1" on every text widget and an opaque
  backgroundColor="#000000" on the screen itself.
- Added compatibility.connectPictureDataSignal(): checked source code
  from github.com/oe-mirrors/yampmusicplayer and github.com/mx3L/
  mediaplayer2 (per user request) and found their own confirmed-working
  PictureData-connection logic; upgraded to the same 3-way check
  (.connect() / .get().append() / plain .append()).
- Fixed a real device issue where the box's own background was still
  visible around MainScreen's window: MainScreen is now a genuinely
  full-screen window (position 0,0, sized to getDesktop(0).size())
  instead of a small centered box, with its entire skin scaled
  proportionally to whatever resolution is detected at runtime.
- Cover art decoding now requests the real "cover" widget size and
  uses AVSwitch().getFramebufferScale() for setPara()'s aspect ratio,
  matching YampMusicPlayer's/OpenPli MediaPlayer's own confirmed-
  working cover art Pixmap implementations (checked per user request)
  instead of the previous guessed values.
- Fullscreen window confirmed fixed on device (default background no
  longer visible at all). Cover art layout redesigned to a modest
  corner square (down from a full-window background) with text moved
  into its own non-overlapping column, modelled directly on
  YampMusicPlayer's own FHD skin (checked per user request) --
  verified programmatically to have zero widget overlap at any
  resolution.

## Removed

None.

## Deprecated

None.

## Known Issues

- getStreamInfo() (compatibility.py -- codec/sample rate/bitrate/
  channels on DeveloperScreen's Runtime Status page) has not yet been
  exercised on a real device; getPlaybackPosition() (elapsed/duration/
  seeking), by contrast, has been confirmed working across multiple
  device test rounds. getStreamInfo() is defensive/best-effort and
  falls back to "Unknown" on any error, but its exact
  iServiceInformation behaviour still needs device confirmation.
- ID3/metadata extraction (Artist/Album) is still not implemented;
  MainScreen and PlaybackInfoScreen continue to show "Unknown Artist"
  / "Unknown Album" placeholders.
- OpenATV compatibility testing pending.

---

# Build 0006

Version

0.6.0-dev

Status

Confirmed working and tested on a real OpenViX 6.8 device across four
rounds; all reported issues fixed and verified. Build 0006 level
achieved per user confirmation. OpenATV testing still pending.

## Added

- LocalizationManager (localization.py): translation loading,
  language selection, fallback, translation diagnostics. Initial
  languages: English (source/fallback), Finnish. Wired through a
  representative subset of user-visible strings across MainScreen,
  BrowserScreen and Main Menu (not full application-wide coverage --
  see docs/Claude_notes_build0006.txt for exactly which strings).
- SkinManager (skin.py): skin metadata loading, compatibility
  validation with automatic fallback to the default skin, and theme
  (colour palette) loading. Three shipped themes: default, dark,
  high contrast.
- Rich tag metadata (metadata.py): pure-Python FLAC (Vorbis Comment +
  STREAMINFO), ID3v2.3/2.4 (MP3) and Ogg Vorbis Comment parsing --
  no external dependency (mutagen etc.) required. Verified against
  real ffmpeg-generated FLAC/MP3/Ogg test files, including embedded
  artwork extraction (exact byte-for-byte match against the source
  image).
- Album artwork priority chain on MainScreen: embedded artwork (FLAC
  PICTURE / MP3 APIC) -> cover.jpg/folder.jpg in the file's directory
  -> bundled default MediaPlayer3 artwork. Artwork is now always
  shown once media is playing.
- PlaybackInfoScreen expanded into General/Technical/File sections
  using real metadata and stream info, replacing the filename-only
  placeholder display.
- DeveloperScreen: new "Metadata & Artwork" and "Localization"
  diagnostic pages; "Compatibility" page extended with Skin/Theme
  information.
- SettingsScreen: Language, Skin and Theme entries, applied
  immediately to LocalizationManager/SkinManager rather than only on
  restart.
- MainScreen's theme colours (background/text/progress) now come from
  SkinManager instead of being hardcoded.

## Changed

- MainScreen's "meta" label shows real Artist/Album from tag metadata
  when available, falling back to the existing "Unknown Artist" /
  "Unknown Album" placeholders otherwise.
- PlaybackController now caches metadata for the current file
  (getMetadata()/getEmbeddedArtwork()), populated in play() and
  cleared on cleanup. PlaybackController still never talks to
  compatibility.py, LocalizationManager or SkinManager directly.

## Fixed

- Restored ARCHITECTURE.MD, which was accidentally dropped during the
  Build 0004 -> Build 0005 documentation copy (its uppercase .MD
  extension didn't match a lowercase glob pattern in the copy script)
  and had been missing from the docs set for two builds. Brought up
  to date for Build 0006 rather than just restored as-is.
- Fixed a real parsing bug found during Build 0006's own testing: MP3
  COMM (comment) frames were decoded with the 3-byte language code
  leaking into the output (e.g. "engMy comment" instead of "My
  comment") -- COMM's encoding+language+description+text structure
  needs different handling than plain text frames. Verified with a
  hand-built COMM frame after the initial ffmpeg-generated test file
  turned out to use a TXXX frame instead, which never exercised this
  code path.
- Fixed a real bug in LocalizationManager's own translation
  diagnostics: the English catalog intentionally ships identity
  translations (msgid == msgstr), which made every successful English
  lookup register as a "missing translation" under the initial
  `result == text` check. Fixed by checking catalog membership
  directly instead.
- Fixed a variable-shadowing bug (`_ = config_manager.get(...)` in
  browserscreen.py, left over from an earlier build) that broke every
  `_("...")` translation call in that method -- Python's function-
  level scoping makes any `_ = ...` assignment shadow an imported `_`
  for the whole function, not just after the assignment line.
- Fixed a real device bug where MainScreen's progress bar showed the
  fullscreen artwork bleeding through its unfilled (black) portion --
  the ProgressBar widget had no explicit backgroundColor, so it was
  effectively transparent. Now uses the theme's "accent" colour as an
  opaque track background.
- MainScreen's Title now shows the real tag Title (when present)
  instead of always showing the filename, per user feedback after a
  real device test -- matches PLAYBACKINFO_SPEC.md's existing
  Metadata Priority rules, which MainScreen wasn't actually following
  yet despite PlaybackInfoScreen using them correctly.

## Added (continued -- device test round 1)

- EXIT now stops playback first (if active) and only closes
  MediaPlayer3 on a second press with nothing playing, matching
  common media player convention -- requested after a real device
  test.
- Added a "custom" theme: Settings gains a "Custom background color"
  entry (hex text input, shown only when Theme is set to "custom")
  that overrides the theme's background colour immediately.
  SkinManager.setCustomColor() validates the value looks like a
  "#RRGGBB"/"#RRGGBBAA" hex colour before applying it, rejecting
  anything else rather than breaking the theme.

## Added (continued -- device test round 2)

- DeveloperScreen: UP/DOWN now scroll pages whose content is taller
  than the details area, with a "(first-last / total)" indicator in
  the page title when a page doesn't fully fit -- requested after a
  real device screenshot showed System Information cut off vertically
  with no way to see the rest.
- MainScreen's text fields (Title, Artist/Album, Playback status) are
  now tall enough for two lines each, not one -- a real device
  screenshot showed a long filename/status line clipped after the
  first line with no way to see the rest.

## Fixed (continued -- device test round 2)

- Fixed a real device bug where switching tracks briefly displayed
  the PREVIOUS track's elapsed/duration/progress (e.g. "01:35 / 02:49"
  moments after starting a fresh track that was actually 10 seconds
  in): play() never cleared the cached position/duration from the
  track that was playing before it, so the stale values remained
  until the next tick() call overwrote them a moment later. play()
  now clears them immediately.

## Added (continued -- device test round 3)

- MediaPlayer3 now stops whatever's playing (typically live TV)
  immediately on open, via the new
  ServiceController.stopPreviousServiceNow() / PlaybackController
  passthrough, instead of waiting until the first track is played --
  requested after a real device test. Distinct from the existing,
  safety-guarded _stopService() (which only ever stops a service
  MediaPlayer3 itself started); also sets the internal
  "_took_over_playback" flag so TV still restores correctly on close
  even if the user never ends up playing anything.
- SettingsScreen's "Startup directory" is now picked via a directory
  browser (Screens.LocationBox.LocationBox, a standard Enigma2 core
  screen), instead of typed as plain text -- requested after a real
  device test.
- Added a configurable "Seek step (seconds)" setting
  (playback.seek_step_seconds) for FASTFORWARD/REWIND; default
  changed from the previous hardcoded 30s to 60s per that request.
  LEFT/RIGHT's shorter 10s step is unchanged.

## Added (continued -- device test round 4)

- Added plugin.png: the `icon="plugin.png"` reference in plugin.py's
  PluginDescriptor previously had no matching file. Confirmed showing
  correctly in the plugin menu on a real device.
- Directory browser (Startup directory) now shows a clear on-screen
  instruction ("Browse to the desired directory, then press GREEN to
  set it as the startup directory") -- GREEN already worked to
  confirm a selection, but this wasn't documented on screen.

## Changed (device test round 4)

- Seek step default reconsidered back to 30 seconds (was briefly
  changed to 60 in round 3, per that round's request; reverted per
  this round's follow-up request).

## Removed

None.

## Deprecated

None.

## Known Issues

- Tested on a real OpenViX 6.8 device across four rounds: metadata
  extraction, embedded artwork, cover art display, Automatic Next
  Track, the plugin menu icon, live TV stopping at startup, the
  directory browser and the configurable seek step were all confirmed
  working, with no MediaPlayer3-related errors in device logs across
  any round. User confirmed "build_0006 tavoitteet on saavutettu"
  (Build 0006's goals have been achieved). OpenATV testing is still
  pending.
- Genuine alternate-layout skin support (third-party skins changing
  widget positions, not just colours) is not implemented -- SkinManager
  handles metadata/compatibility/fallback and theme colours only; see
  SKIN_MANAGER_SPEC.md section 3 for the scope reasoning.
- Theme changes apply immediately to newly-opened Screens, but
  MainScreen's own already-open skin only picks up a theme change on
  its next creation (Enigma2 fixes a Screen's skin once
  Screen.__init__() has run) -- see THEME_SPEC.md section 6.
- TXXX (user-defined text) ID3 frames are not mapped to any metadata
  field; some encoders use TXXX for "comment" instead of the COMM
  frame metadata.py does support.
- Ogg Vorbis embedded artwork is not extracted (FLAC and MP3 are).
- Full application-wide translation coverage is incremental future
  work -- Build 0006 covers a representative subset, not every string.
- DeveloperScreen's VISIBLE_LINES (page scroll size) is a conservative
  estimate, not dynamically measured against the actual widget/font
  size -- Enigma2 has no simple "how many lines fit" query.

---

# Build 0007

Version

0.7.0-dev

Status

CONFIRMED COMPLETE -- device test rounds 1-13, working across four
Enigma2 images: OpenViX, OpenATV, openPLI and OpenBH. Fixed
RadioBrowser connectivity, a real favicon-crash, and missing INFO
handling across every screen (VU+/OpenATV's EPG-substitutes-INFO key
took two rounds to fully resolve). Confirmed the real RADIO/CH+/CH-
action names via a full raw eActionMap log; RADIO now works, but
CH+/CH- appears architecturally unreachable from plugin code on this
Enigma2 setup (see Known Issues). Round 8: every screen is now
fullscreen with theme-aware backgrounds, added a new Gray theme as
the default, added a startup chooser (Internet Radio/Local Music/
Playlists) with a full radio auto-resume fallback chain, and fixed a
real race condition in RadioBrowserScreen's search UI. Rounds 9-13
were a sequence of attempts to fix the box's own video/background
bleeding through behind screen content -- each got closer but didn't
fully resolve it (round 9: widget transparency; round 10: near-black
instead of pure black, incomplete; round 11: 8-digit opaque-alpha
format per the device's own skin.xml, still incomplete) until round
12 found, empirically, that switching every text-bearing widget to a
fixed white background + near-black text reliably avoids the issue;
round 13 then fixed a real skin-registration defect in round 12's own
fix (a widget referenced in the skin XML but never created in
Python), confirmed by device logs across three images. See "BUILD
0007 -- CONFIRMED COMPLETE" below for the full closing summary.
Launching the whole plugin via a global hardware RADIO key from
outside the app remains explicitly out of scope (see Known Issues).

## Added

- StorageManager (storage.py): creates and validates the
  ".mediaplayer3" working directory and nine subdirectories
  (playlists/radio/artwork/cache/logs/imports/exports/backups/
  userdata), with automatic recovery of any directory that goes
  missing later and a safe fallback location if /media/hdd isn't
  available. Every other module gets its application paths from
  StorageManager rather than hardcoding them.
- PlaylistManager (playlist_manager.py): full Extended M3U playlist
  management -- create/delete/rename/load/save, add track/add folder
  (recursive, filters to supported audio extensions), move/remove
  tracks, import (both Standard and Extended M3U; the original file
  is never modified) and export, plus validation that silently skips
  missing files when generating a playback queue. Verified end to end
  including the exact M3U file format written.
- InternetRadioManager (internetradio_manager.py): RadioBrowser
  (https://api.radio-browser.info/) communication using Python's
  stdlib `urllib` (no third-party HTTP library assumed present on the
  receiver), modelled on the endpoint conventions of the pyradios
  reference project (checked per user request) -- including its
  json/url/<uuid> "click counter" convention for resolving the actual
  playable stream URL rather than using the raw "url" field directly.
  Station search (name/country/language/tag), country/language/tag
  lists, multiple named favorite lists, and listening history are all
  implemented; every RadioBrowser request is defensively wrapped so a
  network failure degrades to an empty result rather than raising.
- PlaybackController.playStream()/isPlayingStream(): plays an Internet
  Radio stream URL, reusing the same eServiceReference construction as
  local files -- Enigma2's GStreamer/MP3 service factory already
  resolves http(s):// URIs the same as local paths, so no separate
  playback path was needed. Builds synthetic metadata (station name as
  Title) instead of attempting local tag parsing on a URL.
- MainScreen Internet Radio navigation: while playing a stream,
  LEFT/RIGHT switch between the favorites list and the history list,
  UP/DOWN step to the previous/next station -- local file seeking
  (Build 0005/0006) is completely unaffected, since the two behaviours
  are gated on PlaybackController.isPlayingStream() and a playback
  session is always either a stream or a local file, never both.
- BrowserScreen context menu, bound to INFO rather than OK
  (deliberately -- OK's existing descend-into-folder/play-file
  behaviour is real-device verified across several Build 0005/0006
  test rounds and must not change; INFO was unbound before this and
  reads naturally as "more options"): folders get Play Folder/Add
  Folder to Playlist/Create Playlist, audio files get Play/Add to
  Playlist/Information, playlist files get Play Playlist/Import
  Playlist/Information. Uses standard Enigma2 ChoiceBox/VirtualKeyBoard
  screens.
- PlaylistScreen (playlistscreen.py): dual-panel playlist management
  (playlists / tracks), with Play/Rename/Delete/Export/Information
  context menu for playlists and Play/Remove/Move Up/Move Down/
  Information for tracks. No colour buttons required.
- RadioBrowserScreen (radiobrowserscreen.py): three-panel station
  browsing (stations / region / language) with an information panel,
  search-by-name (INFO key, opens a text entry), and a station context
  menu (Play/Add to Favorites/Create Favorite List/Information). No
  colour buttons required for navigation; INFO doubles as "search"
  here (RadioBrowserScreen has no separate context-menu-vs-search key
  conflict, unlike BrowserScreen, since OK already opens the station
  context menu here).
- Main Menu: added "Playlists" and "Internet Radio" entries.
- DeveloperScreen: added "Storage", "Playlists" and "Internet Radio"
  diagnostic pages.
- SettingsScreen: added Radio default country/language, navigation
  mode and history size entries, plus a YELLOW-key "Clear radio
  history" action -- a deliberate, limited use of a colour button for
  a genuinely occasional, optional action (per user guidance to use
  colour buttons only when necessary).
- ~35 new translation strings added to both language catalogs (menu
  entries, panel titles, dialog labels) for the new screens.

## Changed

None beyond what's listed under Added.

## Fixed

None -- no real-device testing has happened yet this build to surface
device-specific bugs (see Status above).

## Removed

None.

## Deprecated

None.

## Fixed (device test round 1)

- Fixed a real device bug: every RadioBrowser request returned HTTP
  404. The plain "https://api.radio-browser.info/" hostname does not
  serve API requests directly, contrary to this build's original
  assumption -- confirmed against the official API docs, the pyradios
  reference project, and a user-provided example script
  (serverlist_python3.py). RadioBrowser requires resolving
  "all.api.radio-browser.info" via DNS and reverse-resolving each IP
  to an actual mirror hostname, then calling one of those mirrors.
  InternetRadioManager now discovers mirrors once per process
  lifetime and retries each in turn on failure, caching whichever one
  last answered successfully.

## Added (device test round 2)

- Confirmed working on device: Internet Radio search now returns
  real results after the mirror discovery fix above.
- RadioBrowserScreen: CH+/CH- page-jump (10 entries at once) through
  the focused panel, requested after real device testing showed long
  lists (especially languages/countries) slow to scroll one entry at
  a time.
- RadioBrowserScreen: the app's own configured UI language is moved
  to position 2 in the Language panel (right after "Any"), so it
  doesn't require scrolling through potentially hundreds of entries
  to find.
- MainScreen: INFO now toggles between two views ("seek", the
  existing default, and a new "favorites" view showing the current
  folder/playlist/list name at the top and a "N/M" queue/list
  position instead of a duration) instead of opening
  PlaybackInfoScreen directly -- PlaybackInfoScreen remains reachable
  from Main Menu.
- MainScreen: added a RADIO key to toggle between the last-played
  local file and the last-played Internet Radio station.

## Fixed (device test round 3)

- Fixed CH+/CH- not affecting the Region/Language panels: a device
  log showed zero matching key events for any round-2 candidate
  action name (while every other key's own log line did appear), and
  the user reported CH+/CH- only affecting "channels" -- likely the
  keypress falling through to Enigma2's own native channel-zap
  handling since nothing in RadioBrowserScreen's ActionMap claimed it.
  Added "nextBouquet"/"prevBouquet" as further candidates (the
  confirmed real action names for this device's Next/Previous Track
  keys). Still not confirmed for CH+/CH- specifically.
- Fixed _refreshRadioList() always resolving to the "General"
  favorite list regardless of which list was actually selected (a
  pre-existing bug from Build 0007's original radio navigation,
  surfaced while generalizing list cycling below).

## Added (device test round 3)

- MainScreen displays the current radio station's favicon as cover
  art when available (InternetRadioManager.downloadFavicon(), cached
  by URL hash), before falling back to default artwork.
- Radio list cycling (MainScreen LEFT/RIGHT while streaming) now
  cycles through every favorite list the user has created, plus
  history -- previously a hard-coded favorites/history binary toggle
  that never reached any additional lists the user created.
- Local file playlist cycling: the same LEFT/RIGHT (cycle playlists)
  and UP/DOWN (step tracks) navigation radio already had now works
  for local files too, while MainScreen is in favorites view. Top
  label shows the active playlist name; falls back to folder name
  when playback started from BrowserScreen instead.
- PlaylistScreen now shows local playlists AND Internet Radio favorite
  lists together in its left panel (local first, then radio), with
  type-aware context menus, playback and information dialogs for
  both.
- MainScreen's RADIO key refined: pressing it while already playing a
  stream now opens BrowserScreen, instead of silently resuming the
  last local file as it did in round 2 -- clarified by the user as
  "Kun radiotilassa painaa radio-nappia, niin voisi aueta browser."
- Added an opt-in setting (radio.resume_on_start, off by default)
  that resumes the last-played Internet Radio station automatically
  whenever MediaPlayer3 is launched through its own normal
  Extensions/Plugin menu entry.

## Fixed (device test round 4)

- Fixed a real CRASH confirmed by a device log: the whole enigma2
  process exited after RadioBrowser returned the literal string
  "null" for a station's favicon field (not JSON null/empty). That
  string is truthy in Python, so it passed downloadFavicon()'s
  `if not favicon_url` check and reached urllib.request.Request(),
  which raised an uncaught ValueError ("unknown url type: 'null'").
  Added a shared _cleanUrlField() helper that rejects
  "null"/"none"/"n/a" sentinel strings, applied to downloadFavicon()
  and, as defense in depth, to prepareStream()'s url/url_resolved
  fields too, since they come from the same API. Also moved
  urllib.request.Request() construction inside the try/except as a
  second layer of defense.
- Fixed RADIO key showing Enigma2's native "unhandled key" indicator
  on every launch: a full raw eActionMap/InfoBarGenerics log CONFIRMED
  the real action name is "RADIO" (uppercase) -- none of round 2's
  lowercase-style guesses ("radio"/"keyRadio"/"toggleRadio") were
  correct.
- Fixed CH+/CH- still only affecting the stations panel: the same log
  CONFIRMED the real action names are "BOUQUET+"/"BOUQUET-" -- none of
  the round 2/3 guesses, including "nextBouquet"/"prevBouquet", were
  correct (explaining why the round-2/3 device tests showed zero
  matching key events). Also added "InfobarBouquetActions" to
  RadioBrowserScreen's ActionMap contexts defensively, since the log
  didn't show which context group resolves these actions.

## Fixed (device test round 5)

- Confirmed working on both OpenViX and OpenATV.
- Fixed INFO showing Enigma2's "unhandled key" indicator on OpenATV:
  an audit found PlaylistScreen, SettingsScreen and DeveloperScreen
  had no "InfoActions" context or "info"/"showEventInfo" binding at
  all (BrowserScreen/RadioBrowserScreen/MainScreen/PlaybackInfoScreen
  already had it). Added INFO handling to all three: PlaylistScreen
  shows Information for whichever panel/entry has focus, SettingsScreen
  shows the current entry's name and value, DeveloperScreen restates
  the current page.

## Fixed (device test round 6)

- Fixed INFO still not working in MainScreen on OpenATV, after round
  5's fix covered the other screens: the user correctly diagnosed the
  cause -- VU+ remotes have no physical INFO button at all, EPG
  substitutes for it, generating KEY_EPG rather than KEY_INFO. A
  device log's static context dump (captured in round 5's testing)
  showed KEY_EPG resolving to action "showEventInfoPlugin" via the
  "InfobarEPGActions" context, which no screen included. Added
  compatibility.getInfoKeyActionNames() (covering "showEventInfo"/
  "info" for the real INFO key and "showEventInfoPlugin"/
  "InfoPressed" for the EPG substitute) and updated every screen with
  INFO handling -- MainScreen, BrowserScreen, RadioBrowserScreen,
  PlaylistScreen, SettingsScreen, DeveloperScreen, PlaybackInfoScreen
  -- to use it and include "InfobarEPGActions".

## Fixed (device test round 7)

- Fixed INFO/EPG still not working in MainScreen on OpenATV, after
  round 6's fix. A fresh device log confirmed KEY_EPG events kept
  arriving but no "[MainScreen] INFO pressed." line ever followed,
  even with "showEventInfoPlugin" registered. The same context dump
  showed "InfobarEPGActions" actually defines TWO actions for
  KEY_EPG -- "EPGPressed" and "showEventInfoPlugin" -- added
  "EPGPressed" as a further candidate.
- Added 5 translation strings that a device-uploaded DeveloperScreen
  diagnostic dump showed as missing from the Finnish catalog
  ("Cancel", "Information", "Play", "Remove from Playlist", and
  PlaylistScreen's hint text).

## Added (device test round 8)

- Every screen is now fullscreen -- BrowserScreen, SettingsScreen,
  PlaybackInfoScreen, DeveloperScreen, PlaylistScreen,
  RadioBrowserScreen and MainMenu all now use a dynamic,
  desktop-scaled skin (position="0,0", scaled from their own design
  canvas) with the current theme's background colour filling the
  whole display, matching MainScreen's own approach since Build 0005.
  Added compatibility.getDesktopSize() to share the desktop-size
  lookup across every screen.
- Added a new "Gray" theme (background #A0A0A0, dark text for
  contrast) and made it the default theme (was "default").
- MainScreen's OK, when nothing is playing, now opens a chooser
  (Internet Radio / Local Music / Playlists / Cancel) instead of
  always going straight to BrowserScreen. Choosing Internet Radio
  switches to favorites view and resumes the most recent history
  station, falling back to the first station in the "General"
  favorite list, falling back to opening RadioBrowserScreen to search.
- RadioBrowserScreen's search (initial load, filter changes, and name
  search) now shows a "Searching for stations, please wait..." status
  message immediately, deferring the actual blocking network call to
  the next event-loop iteration so the message is guaranteed to
  render first, then briefly shows "Found N stations" before
  reverting to normal -- fixes a real race condition the user
  observed ("Nyt on joskus auennut ikkuna ennen kuin on kanavat saatu
  haettua").

## Fixed (device test round 9)

- Fixed a real bug confirmed by device screenshots: every text Label
  widget on the seven screens converted to fullscreen in round 8
  showed a solid black backdrop instead of the theme's background
  colour -- visible as black boxes around every piece of text against
  the new Gray theme, and per the user, would show the box's own live
  video/background bleeding through instead of solid colour if TV
  were playing underneath. Root cause: Enigma2 Label widgets paint an
  opaque backdrop by default -- the exact issue MainScreen itself hit
  and fixed back in Build 0005 (transparent="1" +
  foregroundColor on every widget), which round 8's conversion of the
  other seven screens never carried over. Added the same
  transparent="1" + foregroundColor to every Label-type widget on
  BrowserScreen, SettingsScreen, PlaybackInfoScreen, DeveloperScreen,
  PlaylistScreen, RadioBrowserScreen and MainMenu, matching
  MainScreen's own working pattern exactly.

## Fixed (device test round 10)

- Fixed the box's own live video/background still bleeding through
  during playback even after round 9's transparency fix. Per the
  user's own hypothesis: replaced every pure-black (#000000)
  background default with near-black (#0A0A0A) -- shipped themes
  (default/dark/highcontrast; Gray was never black), SkinManager's
  built-in fallback colour set and getColor()'s own default
  parameter, and appearance.custom_background_color's default. Pure
  black (RGB 0,0,0) is a known chroma-key value on many DVB/Enigma2
  receivers, where the OSD plane shows the video plane through an
  exact-black pixel instead of painting it; #0A0A0A is visually
  indistinguishable from black but numerically avoids the exact-match
  key.

## Fixed (device test round 11)

- Round 10's fix didn't actually solve the video-bleed-through issue:
  a device screenshot still showed the box's own live video/background
  behind Main Menu. The user identified the real cause and confirmed
  it directly against the device's own skin.xml: Enigma2 skin colours
  are 8-digit "#AARRGGBB", not 6-digit "#RRGGBB" -- this device's own
  skin.xml defines "black" as "#00000000", not "#000000". A bare
  6-digit backgroundColor value (what every screen was still using
  through round 10, regardless of which RGB value was chosen) leaves
  the alpha channel to be read unpredictably rather than reliably
  opaque. Added skin.to_opaque_skin_color(): prepends an explicit "00"
  (opaque, in Enigma2's inverted alpha convention) alpha byte to any
  6-digit colour, applied everywhere a colour becomes a backgroundColor
  attribute (never to foregroundColor/text, which doesn't have this
  failure mode) across all 8 screens. Theme JSON files stay plain
  "#RRGGBB" for portability; only the skin-XML-generation layer adds
  the alpha byte.

## Fixed (device test round 12)

- Round 11's fix still didn't stop the box's own video/background
  bleeding through, confirmed by a further device screenshot. The
  user found, empirically, that a WHITE background reliably avoids
  the issue where gray/near-black backgrounds don't -- visible
  directly in the screenshot: Main Menu's first rows rendered on a
  solid opaque white bar while the rest of the list showed the
  background through. Added skin.PANEL_BACKGROUND_COLOR ("#FFFFFF")
  and PANEL_TEXT_COLOR ("#1A1A1A"): every text-bearing widget (Label
  AND List types) across every screen now uses this fixed pairing
  instead of the active theme's own background/text colours -- the
  theme's colours are now reserved for the outer screen edges only.
  MainScreen additionally gained a dedicated "header_background"
  widget spanning its whole top text area (version/cover/media/meta/
  status), since that area previously had no widget-level background
  at all.

## Fixed (device test round 13)

- Fixed a real skin error confirmed by device logs across OpenATV,
  OpenViX and OpenBH: round 12's new "header_background" widget was
  added to the generated skin XML but never registered as a Python-
  side component -- Enigma2 requires both; the skin XML only styles/
  positions an already-registered widget, it doesn't create one.
  Every device log showed "Component with name 'header_background'
  was not found in skin of screen" for this exact reason. Didn't
  visibly break the screen (Enigma2 skips the one widget it can't
  construct and continues), but was a real defect. Added the missing
  self["header_background"] = Label("") registration.

---

# BUILD 0007 -- CONFIRMED COMPLETE

Confirmed working across four Enigma2 images/distributions: OpenViX,
OpenATV, openPLI and OpenBH (device test rounds 1-13). Every feature
in this build -- playlists, Internet Radio via RadioBrowser, storage
management, the combined local/radio playlist view, fullscreen
screens with a consistent white-panel text rendering that survived
several rounds of investigation into the box's own video/background
bleed-through, the startup chooser and full radio auto-resume
fallback chain, and INFO/EPG key handling across both physical INFO
buttons and EPG-substitute remotes -- has been exercised on real
hardware and confirmed working by the user.

The two remaining Known Issues below (CH+/CH- in RadioBrowserScreen,
and launching the whole plugin via a global hardware RADIO key) are
both deliberate, documented scope decisions rather than open bugs --
see their entries below and docs/Claude_notes_build0007.txt for the
full reasoning behind each.

One purely cosmetic, non-functional quirk remains: OpenATV's own
ChoiceBox skin shows a generic gear/settings icon next to the startup
chooser (no per-choice icon is supplied by MediaPlayer3) -- confirmed
by the user not to affect usability, and not a MediaPlayer3 rendering
issue to fix.

---

## Known Issues

- CH+/CH- in RadioBrowserScreen still doesn't reach the plugin at all,
  despite the confirmed action names from round 4. A device log
  settled this definitively: with RadioBrowserScreen confirmed open
  and correctly handling every other key, CH+/CH- presses in between
  never produced a matching log line from this plugin -- only
  Enigma2's own native InfoBarGenerics binding line appeared, every
  time. This is strong evidence Enigma2 treats CHANNELUP/CHANNELDOWN
  as privileged, InfoBarGenerics-level keys that bypass an ordinary
  Screen's ActionMap entirely -- the same class of limitation as the
  global RADIO-key launch decision below. No further guessing at
  action/context names is expected to fix this; UP/DOWN (confirmed
  working every round) remains the reliable way to navigate. The
  CH+/CH- bindings are left in place as harmless best-effort for other
  images/skins that might route them differently.
- Since round 12, a theme's own background/text colours only affect
  the outer edges of each screen -- all text areas are now a fixed
  white/near-black regardless of the active theme (default/dark/
  highcontrast/gray/custom). This is a deliberate trade-off to
  guarantee readability and opacity over full theme customisation of
  text areas, after three earlier attempts (rounds 9-11) to fix video/
  background bleed-through while keeping theme-driven text colours
  didn't fully work.
- Launching MediaPlayer3 itself via a GLOBAL hardware RADIO key press
  (i.e. from outside the plugin, e.g. from live TV -- "koko pluginin
  käynnistää radio-napilla") is explicitly NOT implemented. This would
  require intercepting/monkey-patching Enigma2's system-level key
  handling (e.g. InfoBar's own ActionMap), which cannot be verified
  without real hardware and risks breaking the receiver's normal
  TV/radio-bouquet behaviour if done wrong across different Enigma2
  images. What IS implemented instead: MediaPlayer3 auto-resumes the
  last-played station when launched normally (radio.resume_on_start,
  opt-in) -- see docs/Claude_notes_build0007.txt for the full
  reasoning behind this scope decision.
- RadioBrowser mirror discovery and the retry logic are confirmed
  working structurally (tested with mocked mirrors: retry-on-failure,
  last-good-server caching), and search now returns real results on a
  real device (round 2).
- Favicon downloading confirmed working on a real device (round 4),
  after fixing the "null"-string crash above; general reachability
  across arbitrary station-hosted favicon URLs (as opposed to
  RadioBrowser's own API, confirmed working since round 1) is still
  less exercised than the rest of the API surface.
- Playlist folder-add ("Add Folder to Playlist") confirmed working on
  a real device.
- Genuine alternate-layout skin support remains out of scope (Build
  0006 decision, unchanged).
- Full application-wide translation coverage remains incremental
  future work; the new screens' dialog/menu strings are covered, but
  not exhaustively.
- "Information" dialogs (BrowserScreen/PlaylistScreen/
  RadioBrowserScreen) are simple MessageBox popups rather than
  dedicated information screens -- a deliberate scope simplification
  given the size of this build.
- DeveloperScreen's Storage/Playlists/Internet Radio pages have not
  been cross-checked against a real device's actual filesystem
  layout (e.g. whether /media/hdd is genuinely the right default
  parent on every supported receiver).

---

# Build 0008

Version

0.8.0-dev

Status

CONFIRMED COMPLETE -- 9 rounds of real device testing (OpenViX,
OpenATV, two receivers including a VU+ Duo2), confirmed by the user.

## Added

Help system:

- HelpManager: loads resources/help/<screen_id>.md and renders a
  lightweight Markdown subset (headings, lists, code fences) into
  plain text -- Enigma2's Label widgets have no rich Markdown
  rendering, so this is a deliberate, readable plain-text conversion
  rather than raw Markdown passthrough.
- HelpScreen: generic scrollable document viewer, built directly on
  DeveloperScreen's already-proven scroll pattern (UP/DOWN line,
  LEFT/RIGHT page, "(first-last / total)" indicator for long
  documents).
- HELP key wired into every screen -- MainScreen, BrowserScreen,
  PlaylistScreen, RadioBrowserScreen, SettingsScreen, DeveloperScreen,
  MainMenu, MusicLibraryScreen -- each opening HelpScreen with its own
  context-sensitive help document.
- HELP key action names (compatibility.HELP_KEY_ACTIONS) are
  PROVISIONAL and unverified on real hardware -- Build 0008 has had
  no device testing at all yet, unlike RADIO/CH+/CH-/INFO in Build
  0007, which all needed real eActionMap log evidence before guessing
  actually worked.

Lyrics:

- metadata.py extended to read embedded lyrics: ID3v2 USLT frames
  (MP3) and FLAC/Ogg Vorbis "LYRICS"/"UNSYNCEDLYRICS" comment fields,
  both feeding a new metadata["lyrics"] field (not added to FIELDS --
  not surfaced in the generic metadata display, only read directly by
  LyricsManager).
- LyricsManager: getLyrics(filepath) tries embedded lyrics, then an
  external .lrc file (parsed with real timestamp support, sorted, and
  correctly skipping non-timestamp metadata tags like [ar:...]),
  then an external .txt file, in that fixed priority order, falling
  back to "Lyrics not available." getCurrentLine() finds the
  currently active synchronized line for a given playback position.

MainScreen information views:

- New lower-right information panel: TEXT cycles Lyrics -> Metadata
  -> Codec Information -> Lyrics... Lyrics show the synchronized
  current line when a .lrc file is available, otherwise the full
  text. TEXT key action names (compatibility.TEXT_KEY_ACTIONS) are
  also PROVISIONAL/unverified.
- New lower-left Previous/Next queue preview: shows the adjacent
  PlaybackQueue item (local files, via a new
  PlaybackController.getAdjacentFiles()) or the adjacent station in
  the current radio list (Internet Radio).

Music Library:

- LibraryManager: scans library.scan_directory (a new config setting,
  independent of Browser's own general.startup_directory), reads
  every supported audio file's metadata via the existing metadata.py
  reader (no third-party dependency), and builds an in-memory index
  browsable by artist/album/track/genre/year and searchable by
  substring match across all of those fields. Never performs
  playback -- always returns a plain list of file paths (a
  PlaybackQueue) for PlaybackController.playQueue(), the same
  convention BrowserScreen/PlaylistScreen/RadioBrowserScreen already
  follow.
- Fixed an inconsistency caught during testing: untagged files
  initially showed generic "Unknown" (metadata.py's own placeholder,
  which is non-empty and so never triggered LibraryManager's `or`
  fallback) instead of "Unknown Artist"/"Unknown Album"/etc. Added an
  explicit check for both.
- MusicLibraryScreen: three-panel browsing (Artists/Albums/Tracks),
  navigation modeled directly on RadioBrowserScreen -- LEFT/RIGHT
  switches panels, UP/DOWN moves within one, CH+/CH- pages 10 at a
  time (same unverified-on-hardware caveat RadioBrowserScreen's own
  CH+/CH- has carried since Build 0007), OK plays at the selection's
  scope (artist/album/track), INFO searches by name, MENU offers
  "Update Library"/"Main Menu". The initial library load (and every
  rescan) uses the same deferred "please wait" timer pattern that
  fixed RadioBrowserScreen's real race condition in Build 0007 --
  applied proactively here since scanning a whole music collection is
  an even slower, more clearly blocking operation than a network
  search.
- Added "Music Library" to the Main Menu (between Playlists and
  Internet Radio) and to MainScreen's startup chooser (OK with
  nothing playing).

## Changed

- MainScreen's skin gained two new widgets (queue_preview, info_panel)
  in the previously-empty area between the progress bar row and the
  hint bar.

## Known Issues

- Unsynchronized (embedded/.txt) lyrics scroll a fixed 5-line window,
  same as synchronized .lrc lyrics -- confirmed readable and working
  correctly, but the user noted more lines could reasonably fit for
  the unsynchronized case specifically. Deferred to a future build.
- TEXT (like INFO before it, fixed in device test round 8) fires on
  both the Make and Break hardware events on at least one remote --
  since it cycles through three states rather than toggling between
  two, this is far less disruptive (each physical press still moves
  forward, just occasionally two steps instead of one) and the user
  confirmed it works correctly in practice. Left as-is; the same
  _isDebounced() guard already added for INFO could be applied here
  too if it ever becomes a real problem.
- LibraryManager's scan is a simple recursive walk with no caching,
  incremental update, or background scheduling -- a large collection
  will take a correspondingly long time to (re)scan. Explicitly
  deferred to a future build per LIBRARY_MANAGER_SPEC.md's "Library
  Updates" section.

## BUILD 0008 -- CONFIRMED COMPLETE

Closing note (device test round 9): Build 0008 went through 9 rounds
of real device testing across two Enigma2 receivers (including a
VU+ Duo2, whose different remote surfaced the INFO/EPG double-fire
issue above), confirmed complete by the user. The build's three major
features -- context-sensitive Help, Lyrics (embedded/.lrc/.txt, with
scrolling display), and Music Library -- are all confirmed working,
alongside two substantial playback-position correctness fixes that
emerged directly from device testing: a GStreamer race condition that
could report a stale position from whatever played previously
(rounds 1-7, fixed with a wall-clock-anchored sanity check and
absolute-target seeking), and a seek-chain corruption bug from
re-querying GStreamer mid-flush (round 9). See
Claude_notes_build0008.txt for the full, round-by-round record,
including the reasoning behind each fix and what device-log evidence
drove it.

---

# Build 0009

## Added

MainScreen 2.0 (three navigable panels):

- New Core module `information_panel.py` (InformationPanel): builds
  each panel's page list dynamically from whatever the current track
  or station actually has, instead of Build 0008's fixed TEXT-cycled
  Lyrics/Metadata/Codec order. Local files: Lyrics (LRC/embedded/TXT,
  each labelled by source), Metadata, Codec. Internet Radio: Radio
  EPG (current programme plus the next three upcoming, when a
  station has schedule data), Now Playing, Station, Codec. A page is
  only ever shown when it has real content.
- MainScreen's skin rebuilt around three panels -- Player (default),
  Playlist, Information -- cycled via EPG/INFO. Each panel's title
  gets a background-colour highlight when active (two overlapping
  rectangles per title, swapped with hide()/show(); a runtime
  foreground/background colour change was deliberately avoided, see
  Fixed below). Directional keys are dispatched by whichever panel is
  active: Player = seek (local)/switch favourite list (radio) on
  LEFT/RIGHT, previous/next track on UP/DOWN; Playlist = move
  selection on UP/DOWN, switch playlist on LEFT/RIGHT, OK jumps
  playback to the selection; Information = switch page on LEFT/RIGHT,
  scroll (or adjust synchronized-lyrics timing, see below) on
  UP/DOWN. The Playlist panel is skipped entirely in the EPG/INFO
  cycle while streaming radio (Player <-> Information only) since
  seeking/playlist-switching moved to the Player panel's own
  LEFT/RIGHT for radio -- the Playlist widget itself keeps updating
  in the background regardless.
- Synchronized-lyrics timing offset: UP/DOWN on a synchronized lyrics
  page nudges a per-track offset instead of scrolling (which would
  conflict with the view's own auto-following of playback position),
  configurable step size (`playback.lyrics_offset_step_seconds`,
  default 5s), shown in the page title when non-zero (e.g. "(+5s)").
- Three new panel-specific help documents (player.md/playlist.md/
  information.md) replace Build 0008's single mainscreen.md; HELP now
  opens whichever matches the active panel.

Finland Radio EPG:

- `epg_providers/Finland_radio_epg/yle_teletext_provider.py`
  (EPGScheduleProvider): Yle's Teksti-TV API -- the only Yle API still
  open to the public (their purpose-built programme/schedule API was
  deprecated in 2021, confirmed from Yle's own developer
  documentation). Covers Radio 1, YleX, Radio Suomi, Vega, X3M.
  Requires the user's own app_id/app_key (Settings -> Yle EPG
  app_id/app_key; tunnus.yle.fi/api-avaimet), never bundled.
- `epg_providers/Finland_radio_epg/bauer_nowplaying_provider.py`
  (NowPlayingProvider): Bauer Media/Rayo Finland -- no official API
  exists, so this reads a station's rayo.fi page's own embedded
  Next.js state directly. Covers all 18 of Bauer's published Finnish
  stations (Radio Nova, Iskelmä, Radio City, Basso, Ysäri, Kasari,
  SuomiRäp, Radio Classic, NRJ, Radio Nostalgia, Radio Pooki, KISS,
  Radio 957, Auran Aallot, Radio Pori, Fresh, Rodeo, SuomiRock).
  Now-playing only (no schedule data was found embedded).
- `epg_manager.py` gained a second provider interface,
  `NowPlayingProvider`, alongside the existing
  `EPGScheduleProvider` -- `getNowPlaying(station=None)` checks for a
  registered provider first, falling back to ICY stream tags exactly
  as before when none is registered or the station isn't streaming.
- New `finland_radio_epg_registry.py`: the piece connecting a
  played-back RadioBrowser station to the right provider above, since
  RadioBrowser identifies stations by an opaque stationuuid this
  project has no way to know in advance -- matches by normalized
  station name instead (best-effort; see Known Issues). Wired into
  every place Internet Radio playback can start
  (playRadioStation()/_playRadioListEntry()).
- MainScreen's top info line ("meta") now shows Now Playing info for
  Internet Radio (previously always "Unknown Artist \u2013 Unknown
  Album" for every station) -- falls back to the current programme's
  title (Radio EPG data) when Now Playing itself isn't available,
  then to the bare station name.

ExtEplayer3 option:

- `Settings -> Use ExtEplayer3 for radio` (off by default): switches
  Internet Radio playback to ExtEplayer3 (service type 5002,
  FFmpeg-based) instead of the default GStreamer-based service.
  Local file playback is never affected. The setting's own label
  shows whether ExtEplayer3 is actually installed
  (`/usr/bin/exteplayer3` present), a safe filesystem-only check.

## Changed

- `os.path.exists()`-based default artwork fallback: MainScreen's
  cover art now always shows *something* (the bundled default
  artwork) instead of a blank area when nothing else is available,
  including at startup before anything has played.
- Radio History no longer accumulates duplicate entries for the same
  station (de-duplicated by stationuuid, most recent moved to the
  top) and no longer reshuffles the list a user is actively browsing
  in the Playlist panel just because a station from it was played.
- Codec Information now falls back to a locally-computed estimate
  (file extension for format, file-size/duration for bitrate on local
  files; RadioBrowser's own station metadata for streams) when
  getStreamInfo() itself can't answer -- see Fixed below for why that
  was usually the case.

## Fixed

- **Startup crash (device test round 1)**: two of the new skin's own
  XML comments used "--" as prose punctuation -- illegal anywhere
  inside an XML comment except its own closing "-->". Python itself
  never catches this (a malformed-XML f-string still compiles and
  runs fine from Python's own point of view); only Enigma2's own
  skin.py actually parsing the string reveals it, which happens on a
  real device, not in this project's stub-based testing. Fixed both
  comments; now standard practice to parse any generated skin string
  with xml.etree.ElementTree before shipping it.
- **Second startup crash (device test round 6)**: the first fix for
  the cover-art startup race (below) used
  `self.onLayoutFinish.append(a lambda)` to defer a widget-instance
  access until Enigma2 had actually applied the skin -- strong
  circumstantial evidence (exact timing match, no other change that
  round touched screen/skin lifecycle at all) points to this as the
  cause of a `TypeError: exec() arg 1 must be a string, bytes or code
  object` crash inside Enigma2's own Screen.createGUIScreen(),
  triggered the moment MainScreen was opened. Replaced with an
  eTimer-based one-shot retry instead -- the same mechanism this
  class already used safely for its periodic refresh timer, avoiding
  a second unverified Enigma2 API in a row.
- Cover art showing blank at startup: `self["cover"].instance` is
  `None` until Enigma2 has applied the skin, which hadn't happened
  yet the moment `__init__` first tried to show the default artwork
  -- fixed by the eTimer retry above.
- Manual scrolling in the Information Panel appearing not to work:
  `InformationPanel.refresh()` reset the scroll position on every
  call, and it's called roughly once per second (the periodic display
  refresh) regardless of whether anything actually changed -- a
  manual scroll was wiped out again within about a second. Now only
  resets when the active track/station itself changes.
- `getStreamInfo()` never actually working since Build 0005 introduced
  it: confirmed via added diagnostic logging that the
  `iServiceInformation` constants it queried (`sAudioType`,
  `sSampleRate`, `sAudioChannels`) don't exist at all on real hardware
  for GStreamer-based file/stream playback (silently skipped, not even
  an error) -- likely DVB-tuning-specific fields never populated for
  this project's own playback path. `sTransferBPS` (bitrate) does
  exist but was consistently -1 ("not available"). Codec name
  specifically also needed `getInfoString()` (a readable string) where
  `getInfo()` (a numeric type ID) was used before, mirroring the same
  distinction already established for `getStreamTags()`.
- Pressing OK or the dedicated PAUSE key while playing Internet Radio
  stopped the stream outright rather than pausing it -- confirmed
  from a real device log (KEY_OK pressed while Now Playing correctly
  showed the current song, followed immediately by the stream
  stopping) that a live stream apparently can't be cleanly
  paused/resumed through this Enigma2 image's playback backend the
  way a local file can. MediaPlayer3's own state then incorrectly
  showed "paused" against an already-dead service, with a later OK
  press unable to bring it back. Now stops the stream cleanly instead
  (the same path the dedicated STOP key already used) and restarts
  the same station fresh (a new prepareStream() call, not attempting
  to revive the old connection) on the next OK press.
- `playRadioStation()`'s own list-name fallback read
  `cfg.radio.navigation_mode`'s raw value ("favorites"/"history", a
  mode selector) and used it as if it were an actual favourite list's
  name when none was given explicitly -- no favourite list is
  literally named "favorites", so this always produced an empty list.
  Confirmed from a real device log/screenshot: selecting an entry from
  the Playlist Panel (added this same build, and itself the direct
  cause -- it omitted the list name) showed the correct list briefly,
  then flipped to a permanently empty "Playlist: favorites".
- History entries never stored a station's favicon URL, so a station
  played from History always fell back to the default artwork even
  after other list types (whose station dicts come straight from
  RadioBrowser) loaded it correctly. Fixed to store it -- and,
  separately, `prepareStream()` now re-enriches a station missing its
  favicon from RadioBrowser by stationuuid before use, breaking a
  self-perpetuating cycle where playing an already-incomplete History
  entry fed the same incomplete data straight back into History again.
- Yle Vega and Bauer's Radio Nostalgia never matched any known EPG
  source: confirmed via a four-image device-testing round that
  RadioBrowser's real names include "radio" between the station's
  Yle/Bauer brand and its name ("Yle radio Vega Ostnyland", "YLE radio
  Suomi, Jyvaskyla") or drop an expected "Radio" prefix entirely
  ("Nostalgia", not "Radio Nostalgia") -- neither convention was
  accounted for in the original hand-written patterns. Fixed both;
  the equivalent-but-untested case for Bauer's other "Radio <name>"
  stations (Classic/City/Pooki/957/Pori) was fixed the same way as a
  precaution, on the same evidence that at least one of them
  (Nostalgia) definitely drops the prefix.

## Known Issues

- Station-name matching in finland_radio_epg_registry.py is
  inherently best-effort (substring match on a normalized name, since
  RadioBrowser's own stationuuid can't be known in advance) -- fixed
  as real mismatches are found via device logs, not guaranteed
  complete for every possible RadioBrowser listing of a Yle/Bauer
  station.
- Bauer Media's Radio Nova and Radio SuomiRock streams are confirmed
  unreliable on at least one tested image regardless of playback
  backend: both GStreamer (recurring "Not Found"/stream-reconnect
  errors) and ExtEplayer3 (a quieter self-stop within about a second
  of "PLAYBACK_OPEN", no user interaction involved) fail the same way
  for these two specific streams, while every other tested Bauer/Yle
  station works normally -- points at a server/stream-side cause
  outside what either backend or this plugin can route around.
  ExtEplayer3 additionally introduced a new, worse problem of its own
  on the tested hardware (roughly a 10-second delay between the
  software STOP command completing and audio actually going silent,
  confirmed to be audio-buffer drain rather than a MediaPlayer3-side
  delay, and affecting local file playback too) -- accepted as a
  known limitation rather than a MediaPlayer3 defect; the setting is
  left available since it remains the documented fix for this general
  class of issue elsewhere, just not on this specific hardware/stream
  combination.
- Yle's Teksti-TV-based schedule data has no equivalent for Bauer
  stations (now-playing only there), and Bauer's own now-playing data
  has no equivalent schedule/upcoming-programme view (Yle only) --
  each source only provides what it was actually confirmed to have.
- CH+/CH- in MainScreen's Player panel remains unverified on real
  hardware, the same open question RadioBrowserScreen/
  MusicLibraryScreen's own CH+/CH- have carried since Build 0007/0008
  -- may be intercepted at the InfoBarGenerics level before reaching
  a custom Screen's ActionMap at all on some images.

## BUILD 0009 -- CONFIRMED COMPLETE

Closing note (multi-image device test round): Build 0009 went through
13 rounds of real device testing, the most extensive testing history
of any build so far -- initially against a single OpenViX device,
with a closing round additionally confirming zero crashes across
OpenViX, OpenPLI, OpenATV and OpenBH in the same session. Both
headline features (MainScreen's three-panel redesign and Finland
Radio EPG) are confirmed working, alongside a substantial list of
bugs found and fixed directly from device-log evidence rather than
guessed at -- including two crashes that reached real hardware (a
malformed-XML skin comment, and an unverified Enigma2 API used to
work around the first fix), both now documented as standing practice
for future skin/lifecycle changes. See Claude_notes_build0009.txt for
the full, round-by-round record, including the complete investigation
into Bauer Media's Radio Nova/SuomiRock streams (GStreamer vs.
ExtEplayer3, both tried, both inconclusive) and the reasoning behind
every fix.

---

## BUILD 0010 -- CONFIRMED COMPLETE

Closing note (19 rounds of real device testing, across OpenViX and
Vu+ Duo2): Build 0010 delivered a three-column browsing model
(Podcasts, Local Files) to match Radio/Music Library's existing
pattern; a full redesign of the File Browser around it; a local
RadioBrowser station database (offline-capable search, manual/
automatic updates); a bundled default Podcast Index and Yle Teksti-TV
API key (obfuscated, matching each other's pattern, always overridable
by a user's own key in Settings); Light/Dark themes; MainScreen's OK
Menu (Back/Stop-Resume/Cancel, plus radio-specific Favorites/history
actions); and Enigma2 main menu integration.

Two real, previously-invisible bugs were found and fixed purely as a
side effect of this work, not reported by any user first: a podcast
episode's URL silently failing every local-file-assuming playlist
validation check (round 5), and every three-column/panel screen's
column-header highlight colours never actually varying by theme at
all since the keys involved were never defined in any theme file
(round 14). One real crash reached a device (round 10 -- a missing
import) and was fixed the same session it was reported. One
deliberate limitation is documented rather than silently accepted or
silently risked: Dark theme does not darken panel content areas,
to avoid reintroducing a real, Build-0007-confirmed rendering bug on
darker panel colours (see THEME_SPEC.md "Dark Theme").

See Claude_notes_build0010.txt for the full, round-by-round record.

---

## BUILD 0010 -- POST-BETA2 FIXES (rounds 67-81, single-device: Vu+ Duo2)

Closing note: everything in this section happened after 1.0.0-beta2's
own multi-platform confirmation (the note above, rounds 20-66, across
OpenViX, OpenATV, OpenPLI and OpenBH) and before 1.0.0-beta3 -- all of
it tested on a single Vu+ Duo2 device only, not yet re-confirmed
across the other three images.

A real, previously-unreported performance bug was found and fixed:
Finland Radio EPG (Yle Teksti-TV / Bauer) had no caching at all,
making a real network request roughly once per second for as long as
a matched station played, blocking the GUI thread each time -- this
was the actual cause of a reported stuttering/lag symptom on certain
stations, root-caused directly from gaps in the device log's own
once-per-second UI-refresh line (round 67). Two related station-count
limits were found and fixed as a result of a user-noticed discrepancy
against radio-browser.info's own website: a client-side display cap
on search results (round 68, now configurable, 0 = unlimited) and a
separate, harder cap on the one-time database download itself (round
69, replaced with real offset-based pagination). The RadioBrowser
User-Agent was expanded to name the runtime environment (Enigma2/
Python version) for that service's own statistics (round 70).

Two real GStreamer position bugs were fixed, both affecting local
playback near the end of a track: a track could end up to ~13 seconds
early because GStreamer's own reported "elapsed" value could get
stuck while the estimated position kept advancing correctly (round
71, catching a logic error in the user's own proposed patch before it
shipped); and the elapsed/remaining time display and progress bar
could separately freeze at full duration/0 remaining for the last few
seconds of a track, fixed by switching the display to the same
estimated-position method already used for lyric sync (round 72).
Both were confirmed fixed on-device (round 73).

PodcastScreen picked up two layout fixes reported from screenshots: a
column header wrapping to two lines on some screens (round 73) and
footer hint-icon text overlapping its own icon, adjusted twice as
follow-up feedback narrowed down exactly which hints still needed
more room (rounds 73-74).

CH+/CH- (page-jump through a list) went through a real, multi-round
root-causing process rather than a guess: round 75's code review
found nothing wrong, but a device log proved the key was never
reaching any Python handler at all; round 76's first fix (a missing
ActionMap context) was itself proven wrong by a second log, which
pointed at the real cause -- a different missing context
("MediaPlayerActions"), already present (and working) in BrowserScreen,
which is why only that screen had ever worked (round 77). Once
reaching the handler, CH+ and CH- turned out to be swapped in the
opposite direction from what was assumed (round 78). All of this was
then rolled out across every screen that pages a list --
MusicLibraryScreen and PodcastScreen had the exact same missing-context
bug, fixed proactively once round 77 established the pattern;
PlaylistScreen gained CH+/CH- for the first time, having never had it
before; and the page-jump size was raised from 10 to 15 entries
everywhere (round 79). Finally, the jump was clamped to stop cleanly
at the top/bottom of a list instead of wrapping past it when fewer
than 15 entries remained (round 80).

HelpScreen's own last line of text was being partially clipped while
scrolling -- fixed by lowering how many lines it estimates fit on
screen and guaranteeing a trailing blank buffer line regardless of
what a given help document's own Markdown source contains (round 81).
That round also reviewed every one of the twelve bundled help
documents against current behaviour and updated the five that had
fallen behind the CH+/CH- work above.

See Claude_notes_build0010.txt for the full, round-by-round record.

---

## 1.0.0-beta3 released to public testing (2026-09-01)

Round 82's documentation pass marked the end of this stretch --
1.0.0-beta3 went into public testing on this date. Everything from
round 83 onward belongs to whatever version comes after it, tracked
in a new section below once there's enough to summarize.

## 1.0.0 released (2026-09-04)

Everything from round 83 through round 106, closing out the work the
beta3 marker above left open. Grouped by theme rather than strict
round order; see Claude_notes_build0010.txt for the full, round-by-
round record.

**Lyrics and cover art downloads (rounds 83-89, 101).** New: download
lyrics for a track or a whole directory (recursive, with a choice of
all/synced-only/plain-text-only) from LRCLIB, and cover art for an
album from MusicBrainz + the Cover Art Archive -- both reachable from
Browser's own action menu, and both gained an automatic retry (with a
distinct "temporarily busy" result) after a device log showed the
respective service occasionally rate-limiting a large batch download
with HTTP 503. A separate, unrelated real crash (MemoryError parsing
a very large local station database on a memory-constrained receiver)
was found and fixed the same way -- caught, logged distinctly, and
degraded gracefully instead of crashing the whole screen.

**Lyrics display overhaul (rounds 87, 93-97).** The Information
panel's own Lyrics page (and a new fullscreen view opened from it)
now show synced lyrics with the current line pinned at a fixed
screen position and rendered in a visibly larger, bold font, with the
immediately preceding/following lines a size in between -- achieved
by padding the scroll window with blank lines near the start/end of a
song instead of shifting it, so the current line's position never
moves. Unsynced (plain-text) lyrics use the same centred window
without the font-size emphasis, since the "current" position there is
only a proportional guess. The fullscreen view lives-updates in step
with the windowed panel, has its own dedicated background image (an
initial attempt reused MainMenu's own background, which turned out to
have its own baked-in icons that didn't fit this screen and were
replaced with a purpose-built one), and UP/DOWN there now adjusts the
lyrics timing offset instead of closing the screen, matching the
windowed panel's own existing behaviour.

**A real, project-wide title-hiding bug (rounds 95-96).** A screen's
own title text could flash on open and then disappear behind its
background image once that image's own asynchronous decode finished
-- a race between Enigma2's own late pixmap update and normal widget
paint order. Found on MainMenu first, then proactively checked (and
fixed) on every other background-image screen rather than waiting for
each to be reported separately: MainScreen, the file Browser, Music
Library, Podcasts, Internet Radio, Playlists, Settings and the lyrics
fullscreen view all had the identical gap. MainScreen and MainMenu
also gained persistent "MediaPlayer3" branding text and (MainScreen
only) a live clock, both coloured to follow the Player panel's own
active/inactive state like every other header text there already does.

**Settings: a real device freeze, and a virtual-keyboard bug that
took several rounds to actually root-cause (rounds 98-106).** A
device log's own full stack trace showed the Startup/Music Library
directory fields hanging the whole receiver inside a directory
browser's own path-resolution call when given a corrupted value --
fixed by validating the stored path before ever opening a browser
against it. The underlying cause (these fields being freely typable
ConfigText, letting a stray key corrupt the path in the first place)
took three more attempts to actually close: guarding OK and number
keys, then LEFT/RIGHT too (neither, it turned out, addressed
Enigma2's own persistent numeric-entry hint bar, which the user
correctly identified as tied to the field's own declared type rather
than to any specific key), until the field's underlying type was
changed to a disguised single-choice selector instead of free text --
which then surfaced a second, subtler bug (the new type's own choice-
validation logic could never actually accept a genuinely new value,
only the one it already had), found and fixed by tracing the logic
through rather than assuming a lack of a crash meant it worked. The
same technique now also backs Radio's own default language/country,
settable directly from Internet Radio's own Language/Region panels
(selecting "Any" clears it instead of setting it, letting a search be
restricted by only one of the two), and promoted to the top of their
own list the same way the app's own UI language already was.
Elsewhere in Settings: Yes/No labels now follow the app's own
language setting instead of the receiver's; Theme and five other
settings were removed as redundant or unused; and the long-unused
"Resume playback (future)" setting was replaced with a real "return
to start of playlist" feature.

**A real search-limit bug (round 104).** "Unlimited results for own
language" was found to only ever affect Internet Radio's own live,
interactive search -- never the actual local station database
everything else reads from, which still capped at the configured
limit ordered by global popularity, missing plenty of real stations
in the user's own language once that cap was smaller than
RadioBrowser's own worldwide count. Fixed with a second, exhaustive
download pass specifically for the user's configured default
language/region (or the app's own UI language if neither is set),
merged into the main pass.

**New languages (round 102).** Swedish, German and Spanish, alongside
the existing Finnish and English -- all 348 user-facing strings
translated, with every %s/%d/{0}/{1} placeholder checked to match
exactly between each string and its own translation across all three.

**Also in this stretch:** MainScreen's own OK menu unified across the
Player and Information panels into a single menu (Back, Stop/Resume,
Show lyrics/cover art fullscreen, Cancel) instead of two different
ones depending on which was active; the file Browser gained "Set as
startup directory"/"Set as Music Library directory" on any directory,
and can now also be opened as a plain directory picker with no
playback controller at all (used by Settings' own directory fields).

### Known Issues

- On OpenPLi specifically, lyrics/cover-art fullscreen text (and any
  other "Bold" font family usage) may not render correctly -- OpenPLi's
  own font registration doesn't include a family literally named
  "Bold", unlike the other three images this project has been tested
  on (OpenATV, OpenBH, OpenViX). Confirmed by comparing font-
  registration log lines across all four images directly. A proper
  fix means bundling and registering a font of MediaPlayer3's own
  rather than relying on the receiver's own image to provide one --
  deferred to a future release rather than attempted as a quick fix.

### 1.1.000 (2026-09-13)

Public release. The sections below group roughly 50 internal test
builds since 1.0.0 into the outcomes that actually matter; the full
round-by-round record (every device photo, every log line, every
false start) lives in the project's own internal notes for anyone
who wants that level of detail.

**Test Skin and Vintage Radio.** Test Skin is a new, writable skin
slot -- drop your own background images into it and MediaPlayer3
picks them up automatically, with a bundled starting template and a
full reference document describing what each screen needs. Vintage
Radio is a permanent, independent skin choice alongside Light and
Dark, built around a warm amber-on-wood-and-brass look developed
through many rounds of real device photos -- available on its own now
without needing Test Skin to get it. Both skins' own colour scheme,
hint bar, and scrollbar styling now carry consistently across every
screen in the app, including the fullscreen lyrics view.

**Buttons now follow standard Enigma2 conventions.** HELP opens the
receiver's own native remote-control button guide on every screen,
the same as any other Enigma2 plugin (on receivers whose Enigma2
build supports this; older ones keep this app's own previous
behaviour automatically, with no loss of functionality either way).
EPG/INFO opens this app's own contextual Information screen
consistently everywhere. A number of actions that used to require
opening a menu first are now direct colour-button shortcuts instead
-- adding to a playlist, adding a radio station to favorites,
subscribing to a podcast, updating the music library, reordering or
removing playlist tracks, and showing lyrics fullscreen, depending on
the screen. The Information guide's own translation setup was also
simplified to match how other Enigma2 plugins handle it, and now
follows your receiver's own system language automatically rather than
offering a separate, independent language choice.

**Finnish translations.** Both of MediaPlayer3's own help systems --
the contextual Information screens and the receiver's own native
button guide -- are now available in Finnish as well as English,
with English shown automatically for any screen or language without
its own translation yet.

**Playback reliability.** Fixed a real, occasionally-occurring bug
where a track could appear to be playing (progress bar advancing
normally) with no actual sound, requiring a manual Stop then Play to
recover -- the app now detects this automatically and recovers on its
own. Track transitions are also more robust against a related timing
issue between stopping one track and starting the next.

**Data no longer silently lost on some reboots.** Playlists,
favorites, and the Internet Radio station list could all fail to
survive a reboot on some receivers, depending on how quickly the
external hard drive finished mounting after startup. The app now
waits a little longer for the drive to become ready before deciding
where to store its own data, rather than falling back to a temporary
location that doesn't survive a restart.

**Other changes.** The Radio station limit can now be set as high as
100,000 (previously capped at 20,000), with a note about the memory
cost of very large values on some receivers. "About", "Playback
Information" and "Developer Tools" were removed from the Main Menu --
all showed information already visible elsewhere, or now logged
automatically instead. The on-screen Information guide for every
screen was corrected to accurately describe what each button
currently does, after several rounds of button changes had left a
few of them describing an earlier layout.

**Known issue**: on OpenATV 8.0.0-beta specifically, the HELP button
opens this app's own Information screen instead of the receiver's
own native button guide. Confirmed to be a limitation of that
specific OpenATV version itself, not of this plugin -- the same thing
happens with HELP in other apps and plugins on the same image, and
there's no way for an individual plugin to work around it.

### 1.2.000 (2026-10-01)

Public release. Roughly 50 further internal test builds since
1.1.000, grouped below by outcome; the full round-by-round record
stays in the project's own internal notes.

**A two-row hint bar for Light and Dark.** Every screen's bottom hint
bar now separates the OK/MENU/EPG-INFO/HELP/EXIT text into its own
row, sitting above the colour-action buttons, instead of sharing one
crowded row with them -- clearer at a glance, and consistent with
Vintage Radio's own look. This started life as an experimental skin
of its own ("System Skin"), built around the receiver's native button-
hint widgets; once that approach was abandoned for a portable one that
works the same way on every Enigma2 image, and its two-row layout was
proven across many rounds of real device photos, it was adopted as
Light's and Dark's own new default layout directly and System Skin
itself was retired -- it no longer appears as a separate skin choice,
and anyone who had it selected is moved to Light automatically.

**Two new settings.** "Show upper hint row" (Settings, default: yes)
hides that new text row on request, across every screen, while the
colour buttons stay fully labelled either way. "Auto-play previous
channel on Internet Radio" (default: yes) controls what happens when
Internet Radio is chosen from the source menu -- resume the last-
played station right away, or go straight to the channel search list
instead.

**Internet Radio search and browsing, much faster.** Browsing a
station list and searching the local database were both slow enough
on some receivers to be genuinely noticeable; both are now backed by
proper indexed lookups, cutting a full search down to roughly 10
seconds (from closer to 25) and smaller result sets to about 1 second.
SQLite support is now a hard package dependency with a graceful
fallback for receivers that don't have it, plus an in-app "Install
SQLite support" action for anyone updating from an older build without
reinstalling the whole plugin. Separately, a real bug meant Settings
could silently revert to its defaults on some receivers after an
Enigma2 restart (though not a full plugin restart) -- fixed.

**Main Menu removed; a few colour-button reassignments.** The
in-app Main Menu (About, Playback Information, Developer Tools) is
gone -- all of it was either visible elsewhere already or logged
automatically instead -- MENU now opens Settings directly. GREEN is
now a single-purpose "Source" button (opens the same source-selection
menu as the dedicated PVR button, on receivers that have one); RED
handles both adding to and removing from a playlist, via a first
choice between the two.

**Smaller real bugs found and fixed.** A translation gap left GREEN's
own hint text showing the untranslated word "source" in Finnish.
MainScreen's own background image was a slightly different aspect
ratio than every other screen's, producing a thin, visible light band
along one edge on dark themes -- corrected to a true 16:9 at the
source. Uninstalling the plugin via opkg used to leave its install
directory (and anything Python had cached inside it) behind, since
opkg only ever removes the files it tracked itself -- fixed by adding
a proper removal step to the plugin's own packaging recipe. A real
crash from an icon widget referenced in a screen's skin with no
matching Python-side component was also found and fixed, along with
the .ipk packaging itself not listing the plugin correctly in
Enigma2's own "Remove Extensions" screen.

**Known issue**: on OpenATV 8.0.0-beta specifically, the HELP button
still opens this app's own Information screen instead of the
receiver's own native button guide -- unchanged since 1.1.000, still
confirmed a platform-level limitation rather than something this
plugin can work around.

**Confirmed across every supported image on a second device.** On top
of the Vu+ Duo2 testing above, this release was separately re-tested
on a Vu+ Uno4K SE across OpenPLI 9.2, OpenATV 8.00 beta and OpenBH
5.6.008. Every feature passed on all three; the only item was
OpenPLI's own long-standing Bold-font-not-found limitation, already
known since 1.0.0 and unrelated to this release.

---

### 1.6.000 (2026-12-01) -- public release

Summary of everything since 1.5.000 (the detailed test-build entries 1.5.001 ... 1.5.016 follow below).

New features

- Jukebox skin (Settings -> Skin): a cream, chrome and neon jukebox design. The main screen has the full jukebox
  picture (Player title and clock plate in the corners); every other window (browser, music library, playlist, podcast,
  internet radio, settings, fullscreen lyrics) got matching backgrounds, dark brown text, a darker list background and a
  dark selection bar. Independent of Test Skin, with its own bundled folder.
- 10-band equalizer (Settings -> Equalizer, BLUE in Settings opens the editor): 29 Hz ... 15 kHz, -12..+12 dB, presets
  (Flat, Bass boost, Treble boost, Vocal, Rock, Pop, Jazz, Classical, Loudness, Custom), GREEN saves your own preset
  ("Custom (saved)"). Switching it on checks the needed GStreamer packages and offers to install them with opkg.
  Playback then runs through MediaPlayer3's own GStreamer pipeline on a worker thread; with the equalizer off nothing
  changes, and a failing pipeline falls back to the normal Enigma2 service.
- New translations: Polish, French, Italian and Portuguese (all machine-made, native checks welcome); Swedish, German
  and Spanish completed. All catalogs contain every text.

Fixes and improvements

- SQLite missing (e.g. a manually copied install): the station search falls back gracefully, the Internet Radio region
  still follows the time zone, and the app offers to install python3-sqlite3.
- Upgrade bug: the package's postrm no longer deletes the freshly installed plugin directory (old versions showed an
  old version number after "updating").
- Fullscreen lyrics overlay fixed; Vintage Radio and Jukebox hint row layouts fixed.
- Settings: the selected row is no longer Enigma2's default grey (all skins).
- STOP then PLAY after Internet Radio now replays the current local track or podcast instead of the radio station.

Notes

- A few things are still open: OpenATV starts time-shifted stations about 6 seconds late; distributions need
  python3-sqlite3 in the recipe's dependencies and a fresh SRCREV; the equalizer's volume control and audio sink
  behaviour may differ between images (Settings -> Equalizer audio output).

---

### 1.5.016 (2026-12-01)

- Fixed: after listening to Internet Radio, then local music (or a podcast), STOP followed by PLAY restarted the radio
  station instead of the current track. The replay now looks only at what was playing last (stream or not), not at
  whether a radio station had ever been played.

---

### 1.5.015 (2026-12-01)

- New translation: Polish (po/pl.po, all 612 texts, machine-made -- a native check is advisable). The language is picked
  up automatically (AVAILABLE_LANGUAGES, the radio "own language" mapping -> polish; the bitbake recipe compiles every
  po/*.po).
- Translation check: the equalizer texts are present in every catalog (fi, sv, de, es, fr, it, pt, pl). One older text
  (the long RadioBrowser database limit description) was missing from fi, fr, it and pt and was added.

---

### 1.5.014 (2026-12-01)

- Equalizer editor: GREEN saves the current gains as a new preset "Custom (saved)" (kept in the settings, appears in the
  preset list and is selected). OK/EXIT still close the editor. The hint line shows the new key.

---

### 1.5.013 (2026-12-01)

- Equalizer editor: the band values did not change with LEFT/RIGHT (a plain integer setting does not step on every
  image; the log showed the key reaching the band row but the value staying put, and the preset row then matched
  "Loudness"). Each band is now a selection list "-12 dB" ... "+12 dB", copied to the real setting on every change,
  and the rows are refreshed after a preset change.

---

### 1.5.012 (2026-11-30)

- The equalizer builds below were first numbered 1.6.000/1.6.001; the version number goes back to the 1.5 series until
  the equalizer has been tested properly (1.6 follows then).
- Settings: BLUE opens the equalizer band editor (hint added to the hint rows).
- Equalizer editor: UP/DOWN are now bound explicitly so the band rows can be reached; the row is detected by index.

### Equalizer test build, first numbered 1.6.001 (2026-11-30)

- Equalizer: fixed GUI freezes (spinner, only the power button helped) while playing local music with the equalizer
  on. The device log showed Enigma2's main thread blocked for seconds inside GStreamer's query_position(). Every
  GStreamer call (state changes, seek, position/duration queries, bus messages, band changes) now runs on one private
  worker thread; the main thread only queues commands and reads cached values.

---

### Equalizer test build, first numbered 1.6.000 (2026-11-30)

- New: 10-band equalizer (29 Hz ... 15 kHz, -12..+12 dB, presets Flat/Bass/Treble/Vocal/Rock/Pop/Jazz/Classical/
  Loudness/Custom). Settings -> "Equalizer" switches it on; on switching on the plugin checks that python3-pygobject
  (GStreamer typelib) and gstreamer1.0-plugins-good-equalizer (+ audioconvert/audioresample/playbin/alsa) are present and
  offers to install them with opkg. "Equalizer settings" opens the band editor (gains are heard live); "Equalizer audio
  output" picks the GStreamer sink (automatic = ALSA, else autoaudiosink).
- With the equalizer on, playback runs through MediaPlayer3's own GStreamer pipeline (equalizer.py) instead of an
  Enigma2 service: pause, seek, progress, lyrics sync, end-of-track, radio ICY titles and codec info are routed to it.
  With it off nothing changes. If the pipeline cannot start, playback falls back to the normal Enigma2 service.
- Not device-tested yet: the receiver's volume control may not affect the own pipeline on every image, and the sink
  choice may need adjusting (Settings -> Equalizer audio output).

---

### 1.5.011 (2026-11-25)

- Settings: the selected row used Enigma2's default grey in every skin; the list now takes the skin's own selection
  colours (selected_row_bg / selected_row_fg) like the other windows.
- Jukebox main screen: the playlist's selected row uses the same dark bar (#4C270E) as the other windows.

---

### 1.5.010 (2026-11-25)

- Jukebox skin: the list background (#DDB377) is now a little darker than the cream panel, so the lists stand out.

---

### 1.5.009 (2026-11-25)

- The Jukebox skin now covers every window, not just the main screen: browser, music library, playlist, podcast,
  internet radio, settings and the fullscreen lyrics view got new backgrounds (cream panels in a chrome frame with an
  orange neon tube, dark plate for the active tab) and matching colours (dark brown text, neon-blue active tab text,
  blue hints, dark selection bar). Layout is unchanged. The pictures are generated from the Test Skin template with
  tools/make_jukebox_screens.py.

---

### 1.5.008 (2026-11-25)

- New skin choice "Jukebox" (Settings -> Skin): an independent copy of the current Test Skin -- the jukebox main
  screen (cream panels in a chrome and neon frame, Player title and clock plate in the corners) and Test Skin's
  pictures and palettes for the other screens. It has its own bundled folder (resources/skins/jukebox/), so it works
  without a .mediaplayer3/test_skin folder; Test Skin stays free for further experiments, like Vintage Radio did.
- Only the main screen has the jukebox look so far; the other screens follow later.

---

### 1.5.007 (2026-11-13)

- Packaging bug found: the ipk's (and the bitbake recipe's) postrm script did `rm -rf` on the plugin directory.
  opkg runs the OLD package's postrm after unpacking the new files on an upgrade, so installing a newer ipk over an
  installed version deleted the new files again (the still-running Enigma2 kept showing the old code from memory, the
  version in the header row did not change). The script now only removes `__pycache__` folders and empty directories.
- Upgrading from a version before 1.5.007 still runs the OLD postrm once: remove the old package first
  (`opkg remove enigma2-plugin-extensions-mediaplayer3`) and then install this one; later upgrades work normally.

---

### 1.5.006 (2026-11-13)

- Test Skin jukebox: the "Player" title moved to the top-left corner and the clock plate (with the clock) to the
  top-right corner of the picture, both outside the arcs, in the black corners.
- Note: Enigma2 keeps a plugin's Python files in memory until the GUI is restarted, so after updating the
  files a full GUI restart is needed (the version in the header row shows which code is running).

---

### 1.5.005 (2026-11-13)

- Test Skin: the main screen now has a "jukebox" design (cream panels in a chrome and neon frame):
  new background picture (mainscreen_player_active.png, hd 1808x1017 / sd 1084x610; clock plate, colour-button
  and key icons and the panel header icons are part of the picture), dark text on the panels, neon-blue
  branding and clock, a five-box hint bar (hint text + colour-button label), a black/grey progress bar.
  The other screens of the Test Skin are unchanged. The earlier amber layout lives on as "Vintage Radio".
- To try it on a receiver that already has a .mediaplayer3/test_skin folder, copy the two pictures into its
  hd/ and sd/ folders (a new folder is filled from the bundled template automatically).
- Found from the 1.5.004 test: an ipk install brings python3-sqlite3 in by itself; copying files by hand does not
  (nor the .po -> .mo catalogs, so the program stayed in English).

---

### 1.5.004 (2026-11-12)

- Found from an OpenViX 6.9.006 log: the distribution's own package of 1.5.000 does not depend on
  python3-sqlite3, so the station search used the slow JSONL fallback ("SQLite not available") and the
  radio's default region (from the receiver's time zone) was not set, because the country name lookup
  existed only for SQLite. The lookup now also works from the JSONL station list and, failing that, the
  system's ISO 3166 table.
- When SQLite is missing, opening Internet Radio now asks once per session whether to install
  python3-sqlite3 (opkg); the old menu entry stays. The reason for a failed `import sqlite3` is logged.

---

### 1.5.003 (2026-11-10)

- Swedish, German and Spanish: the 149 texts added since 1.0 (song identification and submitting,
  background-task messages, RSS feeds, hint rows, key help texts, restore defaults ...) are now
  translated; every language catalog is complete (fi, en, sv, de, es, fr, it, pt).
- vintage_radio skin: the MENU hint and the GREEN icon + label moved 65 px left and widened, the YELLOW label
  widened, so longer translations ("MENU: Impostazioni", "Info a schermo intero") stay on one row.

---

### 1.5.002 (2026-11-09)

- New translations: French, Italian and Portuguese (European Portuguese), complete (all 586 texts).
  The language follows the receiver's system language (fr / it / pt). The Internet Radio
  "own language" promotion now also knows french / italian / portuguese. The bitbake recipe
  compiles every po/*.po file, so no recipe change was needed.
- Note: Swedish, German and Spanish still lack the texts added in 1.4.x (they show in English).

---

### 1.5.001 (2026-11-08)

- Fixed: opening the fullscreen Information view (YELLOW) on a lyrics page could show the lyrics
  text twice, the plain text overlapping the live rows. The text widget started with the static
  lyrics text and hiding it before the widget existed did not take effect; it now starts empty and
  is emptied as well as hidden while the live lyrics rows are shown. (Switching page and back,
  or the windowed view, were never affected.)
- bitbake recipe (mediaplayer3.bb): `:${PN}` override syntax, explicit python3 RDEPENDS,
  all po/*.po compiled, __pycache__ removed, numpy as RRECOMMENDS.

---

### 1.5.000 (2026-11-06) -- public release

The release of the 1.4.001-1.4.012 test series (all of it device-tested on OpenViX 6.9,
OpenPLI 9.2, OpenATV 8.0 and OpenBH 5.6 on a Vu+ Uno4K SE). The detailed entries of the
individual test versions follow below; this is the summary.

**Song identification and AcoustID**
* "Identify song" needs no compiled tools any more: a pure Python port of Chromaprint
  (`chromaprint_py.py`, MIT, bit-identical to the C tool in all tests) runs as a low-priority
  separate process. FFT rewritten with C-level `map()`/`itemgetter` operations (~35 % faster,
  about 7.5 s for a 38 s sample on a Vu+ Uno4K SE); numpy is used automatically when present.
  The released .ipk and the source zip contain no binaries (fixes the Yocto/bitbake `[arch]`
  QA error of the distribution recipe). Compiled `fpraw` tools remain optional.
* The load of an identification is logged (`[SongID]` lines: decoder time, CPU, load average,
  python version, FFT engine).
* **Submit fingerprint to AcoustID** (OK menu while a local file plays): fingerprints the first
  120 s, checks whether the track is already in the database (asks before submitting again),
  submits with the tags (MusicBrainz recording ID from ID3 UFID / Vorbis `MUSICBRAINZ_TRACKID`
  when present, otherwise artist + title) and reports the status. New setting "AcoustID user
  key (for submitting)" with instructions (https://acoustid.org/api-key). The result message and
  the log tell whether the MusicBrainz ID was sent and whether AcoustID already knew the sound
  without a MusicBrainz link.

**Responsiveness: background tasks**
* New `background_tasks.py`. Lyrics and cover art downloads, radio station search, station
  filter lists and database downloads, the music library scan, podcast search / popular /
  episodes / subscribe / refresh, ffprobe codec checks and the Bauer/Yle web now-playing lookups
  run in background threads (results delivered in the GUI thread; a newer job replaces an older
  one; everything is cancelled when MediaPlayer3 is closed). The radio station database is
  thread-safe. A job started from another job's callback is no longer lost (poll-timer fix).
* The running task is shown in the header of every screen ("Internet Radio  -  Searching
  stations...", "Identifying song...", ...), also while another window is open.

**Podcasts**
* **Add RSS feed** (OK menu): any RSS feed by URL, with the previous address shown for editing
  (e.g. Yle Areena series `https://feeds.yle.fi/areena/v1/series/1-50438875.rss`); works without
  Podcast Index keys. New `rss_feed.py`.
* The info text of a selected episode, and the episode description on the main screen, start
  with the publishing date.

**Main screen**
* BLUE cycles the pages of the Information panel (lyrics, metadata, codec, radio EPG ...); the
  panel is no longer "activated", so the `mainscreen_info_active.png` images were removed
  (the .ipk is ~4.8 MB smaller).
* YELLOW = "Info fullscreen": the Information panel's current page fullscreen; LEFT/RIGHT/BLUE
  change the view there, other pages than lyrics scroll with UP/DOWN.

**Settings and defaults**
* "Restore default settings" (last row; API keys are kept).
* Internet Radio's default region follows the receiver's time zone (`config.timezone.val` in
  /etc/enigma2/settings) when none is set.
* Defaults aligned with the help texts: radio station limit 0 (unlimited), play next track
  automatically = yes, unlimited results for own language = yes, radio history size 20.

**Localization and diagnostics**
* The Finnish (and other) catalogs are found on distribution builds that install them to
  `<plugin>/locale/` (OpenViX); the catalog search is logged.
* Startup log lines: `Distribution (/etc/issue)` and `Fonts: Bold=... | Regular=...`.

**Known:** OpenATV starts time-shifted stations about 6 s later (image player buffering).
Text looks slightly crisper on OpenViX than on the other images: its image renders text with a
newer glyph atlas (the same Roboto-Black font is registered as "Bold" on ViX/ATV/BH).

---

### 1.4.012 (2026-11-06) -- test version

* Startup log: `Distribution (/etc/issue): ...` (which distribution the log comes from) and
  `Fonts: Bold=... | Regular=...` (the font files the image registers; the plugin's text uses "Bold").

### 1.4.011 (2026-11-05) -- test version

* **Main screen: YELLOW = "Info fullscreen"** (it was Lyrics / Description): opens the
  fullscreen view of the Information panel's current page (for a podcast episode the
  description page comes first).
* **Fullscreen view:** BLUE also changes the view (with LEFT/RIGHT); pages other than lyrics are
  shown in a ScrollLabel scrolled with UP/DOWN (lyrics: UP/DOWN still adjust the timing).
* **Podcast episode description starts with the publishing date** in the main screen too (the
  date is added where the description is remembered / saved with a download; episodes remembered
  or downloaded earlier keep their old text).

### 1.4.010 (2026-11-05) -- test version

* **Main screen: BLUE cycles the Information panel pages** (lyrics, metadata, codec, radio EPG
  ...) instead of switching the active panel; the panel is no longer "activated", so the
  `mainscreen_info_active.png` background images (all skins/tiers, 4.8 MB) were removed. Hint
  texts: "BLUE: Info". (UP/DOWN scrolling of long non-lyrics pages in the small panel is gone;
  the fullscreen view shows a page in full.)
* **Fullscreen lyrics view:** LEFT/RIGHT now change the view (the same pages, the same shared
  state as BLUE in the main screen) instead of closing; pages other than lyrics are shown in
  full. OK / EXIT / YELLOW close it. The podcast description viewer is unchanged.
* **Podcasts:** the info text of a selected episode starts with its publishing date.

### 1.4.009 (2026-10-29) -- test version

* **Podcasts: add an RSS feed.** OK menu (Available and Subscribed columns) > "Add RSS feed":
  a text entry that starts with the previously entered address (remembered in
  `podcast.last_rss_url`), so e.g. Yle Areena series are added by changing only the last digits
  of `https://feeds.yle.fi/areena/v1/series/1-50438875.rss`. New `src/rss_feed.py` (xml.etree,
  no dependencies; title, artwork, episodes with enclosure, date, duration). The feed is added
  as a subscription (id `rss:<hash>`, `feed_url`), opened/refreshed from its own URL, in a
  background thread with error messages (invalid address, not a feed, download failed, no
  playable episodes). The empty-info line now reads "Press YELLOW to search or OK to add".
* Radio history size default is 20 (it was 50 while the help text said 20).

### 1.4.008 (2026-10-27) -- test version

* **Fix:** a background job started from another job's callback (station filters -> search)
  could be left without its result: the 200 ms poll timer decided to stop before the callbacks
  ran. The search then stayed at "Searching for stations, please wait..." until the next
  action. The idle check now runs after the callbacks.
* Defaults corrected (they now match the setting help texts, and "Restore default settings"):
  Radio station limit 0 (unlimited), Automatically play next track = yes,
  Unlimited results for own language = yes.

### 1.4.007 (2026-10-27) -- test version

**Task indicator in the header text.** On every screen except the player the running task is
appended to the header/status text ("Internet Radio  -  Searching stations..."), so it is
centred with the title and visible when the screen is changed (the separate label of 1.4.006
was clipped off-screen on the other screens). The player screen keeps its own label next to the clock.
**More work moved to background threads:** station filter lists (country/language), the first
music library scan and rescans (a scan builds a new index and swaps it in; a cancelled scan keeps
the old one), podcast search / popular / episode lists / subscribe / refresh, ffprobe codec
checks of stations and episodes (silent), and the web now-playing / schedule lookup of Bauer and
Yle stations (last answer shown meanwhile, refreshed every 15 s; ICY-tag stations as before).
Not moved: the Information panel's ffprobe (opened on request).
**Radio default region from the time zone:** when no default region is set, Internet Radio
uses the country of the receiver's time zone (`config.timezone.val` in /etc/enigma2/settings,
`Europe/Helsinki` or `Helsinki`, matched with /usr/share/zoneinfo/zone.tab; the country name is
taken from the station database by country code). New `src/system_region.py`.
**Settings > "Restore default settings"** (last row, press OK + confirm) restores every setting;
the API keys (AcoustID application/user key, Podcast Index key/secret, Yle app id/key) are kept.

### 1.4.006 (2026-10-26) -- test version

**Background tasks.** New `src/background_tasks.py`: long jobs run in daemon threads and
deliver their result to the GUI thread (200 ms eTimer poll). Moved to the background:
lyrics and cover art downloads (BrowserScreen; they continue when the screen is closed and
report with a message box), radio station search and the station database downloads
(initial, manual and the quiet periodic update; a newer search replaces an older one;
`RadioStationDatabase` is now thread-safe: `check_same_thread=False` + a lock).
Everything is cancelled when MediaPlayer3 is closed (stop event checked between files /
steps; song identification and submission are cancelled too).
**Task indicator in the header row** of every main screen (Main, Browser, Music Library,
Playlists, Podcasts, Internet Radio, Settings): shows the running task ("Identifying
song...", "Downloading lyrics...", "Searching stations..." ...), "(+n)" for more tasks.
**AcoustID submission:** log lines tell whether the MusicBrainz recording ID was sent
(`[SongID] submit: MusicBrainz recording ID SENT (...)` or "not in the tags"), the result
message says the same, and a fingerprint that AcoustID already knows but has not linked to
a MusicBrainz recording is reported (log + message). Folder submission is deliberately not
added (each track has to be checked individually).

### 1.4.005 (2026-10-24) -- test version

**Submit fingerprints to AcoustID (first step, single track).** While a local file is
playing, OK menu > "Submit fingerprint to AcoustID" fingerprints the first 120 s of the
file (pure Python Chromaprint) and submits it with the track's tags to
`https://api.acoustid.org/v2/submit` (gzip POST). The tags' MusicBrainz recording ID
(ID3 UFID `http://musicbrainz.org`, Vorbis `MUSICBRAINZ_TRACKID`) is sent when present;
otherwise artist + title are required. The whole-track duration comes from the player.
Before submitting, the fingerprint is looked up: if it is already in the database
(score >= 0.9) the track is shown and the user is asked whether to submit anyway.
After a submission `submission_status` is checked up to three times (pending/imported).
New setting "AcoustID user key (for submitting)" with help text on where to get it
(https://acoustid.org/api-key after signing in). Log lines `[SongID] submit ...`.
Background pre-fingerprinting of a whole folder and folder submission are planned next.

### 1.4.004 (2026-10-24)

**Faster song fingerprinting.** The FFT in `chromaprint_py.py` was rewritten to use
C-level `map()` / `itemgetter` operations with precomputed twiddles (pure Python path
~35 % faster: 2.9 -> 1.9 ms/frame on the test PC). If numpy happens to be installed it is
used automatically (~1.0 ms/frame); set `MP3_NO_NUMPY=1` to force the pure Python path.
The `STATS` line in the log has a new `fft=` field (`numpy x.y.z` or `pure python`).
Results remain bit-identical to the C tool on all 8 test signals and on empty/tiny/odd-length
input, with both engines.

### 1.4.003 (2026-10-24)

**Song identification without compiled tools.** New `src/chromaprint_py.py`: a pure Python
port of Chromaprint's default algorithm (MIT licence, Lukas Lalinsky), bit-identical to
the C tool in 8 tests (music-like signal, noise, sweep, gap, quiet, short, silence,
clipped). It runs as a separate python3 process at lower priority (no GIL stalls of the
Enigma2 GUI) fed with the PCM from gst-launch-1.0 / ffmpeg. The compiled `fpraw` tools
are now optional: used when present and working, otherwise the Python port. The released
.ipk no longer contains binaries. On a fast PC the 38 s sample takes ~0.9 s of CPU
(3 ms per frame); receivers will be slower.
Load tracking in the log (`[SongID]` lines): system line (CPU model, cores, memory,
python version), per decoder run time, per tool run (wall, child CPU, load average
before/after, frames, ms/frame, peak memory, python version) and the total
identification time with CPU used by this process and by child processes.

### 1.4.002 (2026-10-24)

OpenViX distribution build: the plugin stayed in English there. The distribution
recipe installs the catalogs as `<plugin folder>/locale/<lang>/LC_MESSAGES/<name>.mo`
instead of `resources/locale/...`, and a missing catalog fell back to English silently.
localization.py now searches both folders (and accepts any single .mo name in the
folder), and the diagnostics log has a `[Diagnostics] catalog:` line showing the file
found, or "NO CATALOG FOUND" with the searched folders. (The distribution version string
`1.0+git17` is the OE package version; the plugin shows its own `__version__`.)

### 1.4.001 (2026-10-22)

Packaging only. The source tree / zip contains no prebuilt binaries any more
(`src/bin/README.txt` explains how to build them with `tools/fpraw/build.sh`);
the released .ipk contains the three fingerprint tools as plain files in
`bin/` (fpraw-arm, fpraw-mipsel, fpraw-aarch64). This also fixes the Yocto
`[arch]` QA error of the allarch recipe, since the recipe builds from the
source tree. The plugin still accepts both plain and `.gz` tools and reports
a missing tool in the "Identify song" message.

### 1.4.000 (2026-10-22) -- public release

First release of the 1.4 series, built from the 1.3.001-1.3.024 test
series (all confirmed on OpenViX 6.9, OpenPLI 9.2, OpenATV 8.0 and
OpenBH 5.6 on a Vu+ Uno4K SE). Compared with 1.3.000:
- **Radio recording** (also HLS .m3u8 streams) and **radio time shift**
  (pause, rewind, jump to live, record from the buffer; FLAC/Ogg/HLS
  supported).
- **Identify song** (OK menu): Chromaprint fingerprint + AcoustID. A tiny
  static fingerprint tool is bundled for ARM, MIPS and AArch64
  (`src/bin/fpraw-*`, source and build script in `tools/fpraw/`,
  licences in THIRD_PARTY_NOTICES.md); audio decoded with gst-launch-1.0
  (ffmpeg as a fallback). Bundled default AcoustID key (obfuscated).
- **Playlist track details**, radio chooser opens the radio browser,
  **front panel text** (artist - title), favicon/station info fixes.
- (1.4.000 packaging was reworked in 1.4.001, see above.) The x86 test build
  of the fingerprint tool is not shipped.
- Known: OpenATV starts time-shifted stations about 6 s later (image
  player buffering).

### 1.3.024 (2026-10-22)

Tuned from the 1.3.023 device log (radio matches: Spice Girls / Sam Brown
"Stop", Miley Cyrus): all matches came from the first window with 23-41 s of
audio and scored the same (86 % at 23 s and 41 s), the shifted windows never
matched and cost ~8 s of failed lookups each. Radio sample is now 28-38 s
from the song start and a single window is fingerprinted.

### 1.3.023 (2026-10-22)

Radio song identification: the sample from the song start is now up to
90 s long and is fingerprinted in up to three windows (start offsets 0, 12
and 24 s, 60 s each); each window is looked up with the guessed track
lengths. Helps when the start of the sample contains the end of the previous
song or a jingle. The sample provider now receives the stop event.

### 1.3.022 (2026-10-22)

Device log (1.3.021): files are identified correctly (Ace of Base, 97-99 %).
Radio failed: the sample was the last N seconds, so it began mid-song or at
the end of the previous one, and AcoustID matches best from the song start.
Now the radio sample starts at the last Icy title change (2 s earlier),
is waited for until 25 s of the song are buffered (max 45 s wait) and lasts
up to 60 s. Without an Icy title change (HLS etc.) the last 40 s are used.

### 1.3.021 (2026-10-22)

Device log (1.3.020): fingerprints were made correctly and AcoustID answered
"ok" but with no results. Cause: the `duration` sent to AcoustID must be the
length of the whole track, not of the sample. Files now send the real track
length; for radio (unknown length) typical song lengths 120-420 s are tried
one after another. Radio sample lengthened to 40 s.

### 1.3.020 (2026-10-22)

Device log (1.3.019, Vu+ Uno4K SE) showed: bundled fpraw-arm runs, gst-launch-1.0
decodes, but this ffmpeg has no raw `s16le` muxer. Decoder order is now gst
first, then ffmpeg (WAV output, header stripped). The log also shows the
fingerprint head and the AcoustID reply (scores / recording counts, API
errors) to find out why nothing was matched.

### 1.3.019 (2026-10-22)

Song identification diagnostics: the decoder output is now read by the
plugin itself; the log shows the sample size, the PCM byte count, the
decoder's exit code and its stderr, so a "not recognized" result can be
traced to the failing step. ffmpeg runs with `-v error`.

### 1.3.018 (2026-10-22)

**Song identification without fpcalc.** Receivers have no `fpcalc` or
Chromaprint package, so the plugin now bundles its own fingerprint tool.
- `src/bin/fpraw-arm`, `fpraw-mipsel`, `fpraw-aarch64` (+ `fpraw-x86` for
  testing): static Chromaprint builds reading raw 11025 Hz mono PCM from
  stdin. Output verified identical to fpcalc's under qemu on all targets.
  The right build is picked from the ELF header and test-run (`-v`); the
  executable bit is set at first use.
- PCM comes from ffmpeg when present, otherwise `gst-launch-1.0`
  (decodebin ! audioconvert ! audioresample ! S16LE/11025/mono ! fdsink).
  A real `fpcalc` (configured path / PATH) is still used first if found.
- Bundled default AcoustID key (obfuscated like the other bundled keys);
  a key in Settings overrides it.
- New messages for "tool does not run" and "no decoder"; the log
  ([SongID]) names the build, CPU and decoder used.
- Pure-Python fallback not implemented (only if the binaries fail on a
  real device).
- Recipe: package is no longer pure noarch in content (binaries inside).

### 1.3.017 (2026-10-22)

**Song identification (test build).** Per direct request, modelled on
pyacoustid. OK menu > "Identify song" (while a station or a local file
plays) fingerprints an audio sample with Chromaprint's `fpcalc` tool and
looks it up from the AcoustID service; the result (artist - title,
album, match percentage) is shown in a message.
- Radio: the last ~25 s of the time shift buffer (works for HLS too), or
  a fresh 25 s capture of the stream when time shift is off (not HLS).
- Local files: the file itself (first 60 s). Remote podcast episodes are
  not supported.
- Needs the user's own free AcoustID application key (Settings:
  "AcoustID application key", from acoustid.org/new-application) and the
  `fpcalc` tool installed on the receiver (found automatically, or set
  "fpcalc path"). No Python dependencies (urllib only). The receiver
  needs internet access to api.acoustid.org.

---

### 1.3.016 (2026-10-21)

**Front panel text.** Per direct request. The receiver's front display
(which shows the screen title) now shows what is playing instead of the
plugin name and version: "Artist - Title" for files and podcasts,
"Station: now playing" for radio, prefixed with "|| " while paused and
"REC " while recording. With nothing playing it shows the plugin name and
version as before. Implemented by keeping MainScreen's title equal to
this text (MainScreen._setFrontPanelText). A custom front-panel layout
per display model is not included.

---

### 1.3.015 (2026-10-21)

**Track details in the playlist view; Internet Radio choice opens the
station browser while a station plays.** Per direct request.
- Playlists: with the Tracks column focused, the information area at the
  bottom shows the highlighted entry's details: for files artist, album,
  title and duration; for podcast episodes podcast, episode and duration;
  for radio recordings station, file name and recording length; for
  radio favorites the same station details as the station browser
  (codec, bitrate, country, language, tags).
- Source menu (the "What would you like to open?" choice): choosing
  Internet Radio while a station is already playing opens the station
  browser instead of restarting the last station.

---

### 1.3.014 (2026-10-20)

**Cover art stopped loading after playing from the playlist.** The
1.3.013 log showed every later decode failing: when a queued decode was
started in the loader's callback, the finished result had not been
collected with getData(), and ePicLoad refuses new work until it is.
The callback now collects (and discards) the old result before starting
the newer decode.

---

### 1.3.013 (2026-10-20)

**Cover art disappeared (regression of 1.3.012).** The queued decode
was started from inside ePicLoad's own callback, which the loader
rejects, and the failure hid the cover (also for local music). A queued
or rejected decode is now retried 200 ms later, up to 8 times, before the
cover is hidden.

---

### 1.3.012 (2026-10-20)

**Cover art decode race and station index.** The 1.3.011 log showed the
real causes:
- Two cover-art decodes started within milliseconds (once when playback
  starts, once after the playlist/search screen closes) and ePicLoad
  rejected the second ("startDecode() reported failure"), so the new
  favicon never appeared. A decode is now queued while one is running.
- The station boxes and the information panel show
  `_radio_list[_radio_index]`; after playing from a favorites list the
  index still pointed at the previous station. It now points at the
  station that is playing (History is used if it is not in the active
  list).

---

### 1.3.011 (2026-10-20)

**Station details and favicon after playing from other screens.**
- Starting a station from a radio favorites list in the playlist view
  changed the audio but not the station details on the main screen;
  MainScreen now learns which station is playing (the active list is
  kept).
- After choosing a station in the Internet Radio search the details were
  updated but the favicon could be the previous station's; MainScreen
  now uses the fully prepared station (InternetRadioManager.
  getLastPrepared()) instead of the lighter history entry, and reloads
  the cover.

---

### 1.3.010 (2026-10-20)

**Time shift: FLAC and Ogg stations resume after pause.** The 1.3.009
log showed GStreamer rejecting a FLAC stream started from the middle of
the buffer ("Could not determine type of stream"). The time shift now
remembers the stream header (FLAC metadata blocks / Ogg header pages)
and sends it first whenever playback or a recording starts from the
middle of the buffer; Ogg streams are also started at a page boundary.
HLS pause/rewind confirmed working.

---

### 1.3.009 (2026-10-19)

**Time shift for HLS stations.** Per direct request. The HLS follower
moved to its own module (hls_support.py) and is shared by recording and
time shift. HLS stations are now buffered like other stations: pause,
rewind, jump to live and recording from the time shift all work. The
live edge is held back by about one segment so playback does not run dry
between segments.

---

### 1.3.008 (2026-10-19)

**HLS radio recording; FF goes live.** Per direct request.
- Start recording now works for HLS (.m3u8) stations. MediaPlayer3
  follows the playlist itself (no ffmpeg needed on the receiver):
  picks the audio-only variant of a master playlist, downloads the
  segments as they appear and writes the audio into one .aac / .mp3 (or
  .m4a) file, which is added to "Recordings (Radio)". MPEG-TS segments
  are unpacked to plain audio. Encrypted HLS streams (AES-128 /
  SAMPLE-AES) are refused with a message.
- Time shift: pressing FF when the delay is not more than the seek step
  (e.g. under 30 s) now jumps straight to live (delay 0) instead of
  stopping at 3 seconds.
- Time shift itself still does not buffer HLS stations (they play
  directly).

---

### 1.3.007 (2026-10-18)

**Time shift: pause and rewind keys now work.** The 1.3.006 device log
showed MainScreen still blocking both for radio: PAUSE stopped the
stream (ending the time shift) and the seek keys returned early.
Both now go to the time shift buffer while it is active. Also, stopping
a time shift no longer blocks the UI for a few seconds on https streams
(the connection is closed in the background).

---

### 1.3.006 (2026-10-18)

**Radio time shift (test build, not yet confirmed on a device).** Per
direct request; the version stays in the 1.3 series until everything has
been tested on the other image types too.
- While an Internet Radio station plays, the stream is buffered on disk
  (hidden `.timeshift` folder inside the recording folder) and the player
  plays it through a small local relay. The buffer is limited by length
  (setting "Time shift length (minutes)", default 120) and deleted when
  playback stops or the station changes.
- The main view's total time grows while you listen; the remaining time
  shows the delay behind live. PAUSE stops the playhead (and the audio);
  the delay grows meanwhile. FF / RW (the seek keys) move through the
  buffer; LEFT / RIGHT still change the radio list.
- OK menu: "Jump to live" appears when you are more than 3 seconds
  behind.
- Start recording with time shift history asks: from the start of the
  time shift, or from now. The recording is read from the buffer.
- Stream titles (Icy) are kept in sync with the playhead.
- Streams that cannot be buffered (HLS, playlists) play directly as
  before. If the buffer fails (disk full, connection lost), a message is
  shown and the station continues directly.
- New settings: "Radio time shift" (default yes) and "Time shift length
  (minutes)". Needs a recording folder on disk/USB (not /tmp).

---

### 1.3.005 (2026-10-18)

**Deleting recorded files and refreshing the Recordings playlists.**
Per direct request.
- In the "Recordings (Radio)" / "Recordings (Podcast)" playlists,
  removing a track (RED, or Remove from Playlist in the track menu)
  now asks: "Remove from Playlist" or "Delete file". Delete file asks
  for confirmation and removes the recording and its information file
  from the disk, and the track from the playlist. Only files in a
  Radio or Podcast recording folder can be deleted this way.
- OK on one of these playlists has a new "Update" choice that adds the
  files found in the recording folder (Radio or Podcast) that are not
  in the playlist, e.g. ones removed from it earlier. Podcast files get
  their title and podcast name from the information file.

---

### 1.3.004 (2026-10-18)

**Podcast download progress and episode information file.** Per direct
request after device testing of 1.3.003.
- The download's progress now shows on the Podcasts screen's top line
  ("Downloading: 45% - <episode>") while you are in that screen (the
  "DL n%" on the main screen's status line was not visible there), and
  on the main screen also when nothing is loaded.
- A downloaded episode gets a small information file next to it
  (same name, `.json`) holding the podcast name, episode title and
  description. When the recording is played, the main screen shows
  them as for a streamed episode: podcast name and episode title in
  the top boxes, the description as the Information panel's first
  page, and YELLOW shows it fullscreen.

---

### 1.3.003 (2026-10-18)

**Podcast episode recording.** Per direct request, following the
confirmed radio recording of 1.3.002.
- In the Podcasts screen, OK on an episode offers "Record episode".
  The whole episode is downloaded in the background (the same
  recording folder as radio, `Podcast` sub-folder) while you keep
  listening or browsing; the main screen's status line shows "DL n%".
- File names: `<podcast>_<episode>.<ext>`.
- A dropped connection is resumed from where it stopped when the
  server allows it; an incomplete episode is deleted and reported.
- The finished file is added to the local playlist "Recordings
  (Podcast)" (created automatically) with the podcast name, so it can
  be played from the Playlist screen. One download at a time; it
  continues if you leave MediaPlayer3.

---

### 1.3.002 (2026-10-17)

**Internet Radio recording.** Per direct request.
- While a radio station plays, the OK menu offers "Start recording" /
  "Stop recording". The stream is copied to a file by a background
  thread as received (mp3/aac/ogg, no re-encoding); listening is not
  affected. The status line shows "REC h:mm:ss <station>" meanwhile.
- File names: `YYYY-MM-DD-hh.mm_<station>.<ext>` (a number is added if
  the name is taken), in the `Radio` sub-folder of the recording
  folder.
- New setting "Recording folder". Empty (default) = a `Recordings`
  folder in MediaPlayer3's own data folder on disk/USB; with no disk
  (data folder in /tmp) recording is refused with a message. Needs
  100 MB free to start and stops when less than 20 MB is left.
- A finished recording is added to the local playlist "Recordings
  (Radio)" (created automatically; "Tallennukset (Radio)" etc. in the
  other languages), so it can be played from the Playlist screen like
  any playlist.
- Recording ends when the station is changed, playback is stopped or
  MediaPlayer3 is closed. A dropped connection is retried a few times.
  HLS (m3u8) and playlist-type addresses are reported as not
  supported. Podcast recording and timeshift come later.

---

### 1.3.001 (2026-10-17)

**YELLOW also closes the fullscreen lyrics/description view.** Per
direct request: the button that opens the fullscreen view now closes
it too (OK, EXIT, LEFT and RIGHT still do). The hint line shows it.

---

### 1.3.000 (2026-10-08)

Public release. Roughly 23 further internal test builds since
1.2.000, grouped below by outcome; the full round-by-round record
(every device log, every false start) stays in the project's own
internal notes (Claude_notes_build0010.txt). Confirmed on a Vu+ Uno4K
SE across OpenViX 6.9, OpenPLI 9.2, OpenATV 8.0.0-beta and OpenBH
5.6.008.

**Podcasts, much more complete.** The Available column is now titled
just "Available". OK always offers "Fetch popular podcasts" (Podcast
Index's trending list) and "Search"; YELLOW opens the same menu. BLUE
(with its own button in the hint bar) chooses the podcast language --
the receiver's system language by default, "All languages", or one of
14 languages -- applied to popular podcasts and to search results
(podcasts that declare a different language are filtered out). Search
and popular podcasts now ask Podcast Index for up to 1000 results, and
the new Settings entry "Podcast search limit" (10-1000, default 1000)
controls that. The top line shows how many podcasts were found
("Search: word (N podcasts)"), the log records how many the service
returned and how many were kept after the language filter, and when
the Podcasts screen is opened again (for example from the main
screen) the Available column shows the previous result with the same
item selected, as Internet Radio already did. HTML left in feed
descriptions is stripped everywhere it is shown.

**Podcast episode information on the main screen.** While an episode
played (or added to a playlist) from the Podcasts screen is loaded,
the top box shows the podcast's name with the episode's title below
it, and its description is the first page of the Information panel.
YELLOW (whose hint now reads "Description") shows the description
fullscreen in a larger font as plain text, scrolled manually with
UP/DOWN -- no automatic scrolling. Anything else still shows lyrics on
YELLOW. The OK menu also offers "Show description fullscreen".
Descriptions are remembered per episode (last 300).

**The Information panel follows the best available information.**
When the track or radio station changes, the panel now shows the page
kind you last chose with LEFT/RIGHT if the new item has it, otherwise
the best available page (lyrics, description or programme info
first). A track without lyrics shows other information, and the next
track with lyrics brings the lyrics back; a station with programme
information switches to it automatically. Without a manual choice the
panel always shows the best page.

**No more freezing when seeking inside a podcast.** Seeking inside an
episode streamed over http(s) made the HTTP source reconnect and block
Enigma2's main thread (one RIGHT press sends two seeks, +30 s and
+10 s). Seeks inside network files are now debounced: the displayed
position moves at once, but only one real seek is sent, 0.7 s after
the last request. Local files seek exactly as before.

**Holding CH+/CH- no longer drifts onto the wrong column.** A held
CH+/CH- key's repeat events were silently landing on whichever list
widget the screen had built first instead of the column shown as
active (most visible in Internet Radio, where an unfiltered search
can list up to 1500 stations). After several rounds of diagnostics the
real cause was found and fixed with a drift-correction timer that
notices the unwanted movement and replays it on the correct column,
including the case where the first or last entry is selected. It is
in use in Internet Radio, the file Browser, the Music Library and the
Playlist screen (device-confirmed in all except the Music Library,
whose test collection was too small to hold the key long enough; it
uses the same code).

**Internet Radio.** Browsing every station without any filter is now
capped at 1500 results and takes about 2 seconds instead of about 10;
a capped search reports "Found 1500/59814 stations" so it is clear
the smaller number is a deliberate limit. Filtered searches are
unchanged (about 1 second).

**Playlists and skins.** The main player's RED button query gained
"Edit playlist" (opens the Playlist screen; RED now also works with
nothing playing). On Vintage Radio the six non-main screens (Browser,
Music Library, Internet Radio, Podcasts, Playlists, Settings) now use
the same two-row hint bar as Light and Dark, including the "Show
upper hint row" setting.

**OpenPLI text fixed.** Text that used the "Bold" font did not render
on OpenPLI. MediaPlayer3 now registers OpenPLI's own bundled bold
font under that name when the image has none; nothing changes on the
other images.

**Known issues.** On OpenATV 8.0.0-beta the HELP button still opens
this app's own Information screen instead of the receiver's native
button guide, and EXIT while music is playing closes the whole plugin
at once instead of stopping playback first as on the other images --
both confirmed platform differences, not fixable from the plugin. The
non-held column's active row still flickers slightly while CH+/CH- is
held on the screens above (cosmetic, left as is). One RIGHT press in
the Player view sends a 30 s and a 10 s seek together.

---

Closing note (a second, much larger round of device testing since the
note above -- 47 further rounds, across OpenViX, OpenATV, OpenPLI, and
OpenBH): starting from a user-provided mockup, every one of
MediaPlayer3's eight screens (Music Library, Internet Radio, the file
Browser, Podcasts, Playlists, the Main Player, the Main Menu, and
Settings) was redesigned around a shared background-image system --
rounded cards, colour-coded active/inactive panel headers, consistent
iconography (several icons hand-cropped from the user's own reference
mockups, several more drawn fresh to match), and full Light/Dark
support with matching HD/SD resolution tiers. MainScreen and Settings
each gained a new per-item information display (Now Playing details
and a description panel respectively; a per-setting help line for
Settings) that didn't exist before. The redesign proceeded one screen
at a time, each validated independently before moving to the next,
following the exact same background-image mechanism validated first
on Music Library (rounds 36-39) and reused with only cosmetic changes
(icons, column counts, hint-row wording) for every screen after it.

Two real, previously-invisible bugs were found this way that had
nothing to do with the redesign itself: a concurrent background-image
decode race (confirmed directly from a device log's own "startDecode()
reported failure", round 62) that could affect any of the newly-
converted screens under a slow enough decode, not just the one it was
first observed on; and a widget insertion-order bug on Settings (round
63) that made its own background image paint over the config list's
text instead of underneath it, root-caused directly from the user's
own description of watching it happen rather than guessed at. Two
real crashes reached a device during this stretch (round 60 -- an
import removed by mistake while cleaning up after the redesign; round
61's own attribute fix was a real improvement but not the actual
cause, discovered by a user-run diagnostic build in round 62 before
round 63 found the true one), both fixed the same session they were
reported, and both traced to a specific, named line in a device log
rather than assumed.

MediaPlayer3 now also defaults to the receiver's own current Enigma2
system language automatically (a new "System" choice, Settings ->
Language, replacing the previous always-Finnish default) -- resolved
fresh every time the language is actually applied, so a receiver's own
later OSD language change is picked up automatically too, not just at
MediaPlayer3's own first install.

See Claude_notes_build0010.txt for the full, round-by-round record.

---

# Build History

| Build | Version | Status |
|--------|---------|--------|
| 0001 | 0.1.0-dev | Initial prototype |
| 0002 | 0.2.0-dev | Architecture improvements |
| 0003 | 0.3.0-dev | Stable controller architecture |
| 0004 | 0.4.0-dev | Screen architecture redesign |
| 0005 | 0.5.0-dev | Playback experience: queue, progress bar, Auto Next |
| 0006 | 0.6.0-dev | Customization & rich metadata: localization, skins/themes, tag metadata, artwork |
| 0007 | 0.7.0-dev | Media collections: playlists, Internet Radio (RadioBrowser), storage management |
| 0008 | 0.8.0-dev | Music discovery & help: Music Library, lyrics, MainScreen info views, context-sensitive help |
| 0009 | 0.9.0-dev | MainScreen 2.0 & Radio EPG: three-panel navigation, Finland (Yle/Bauer) radio EPG, ExtEplayer3 option |
| 0010 | 1.0.0-beta2 | Three-column browsing everywhere, File Browser redesign, RadioBrowser local database, bundled API keys; full background-image Light/Dark skin redesign across all eight screens; automatic system-language detection; main menu integration |
| 0010 | 1.0.0-beta3 | Finland Radio EPG caching (fixed a real stuttering/lag bug), configurable radio station limits with real pagination, GStreamer position fixes (premature track end, frozen elapsed/remaining display), PodcastScreen layout fixes, CH+/CH- page-jump fixed and rolled out across five screens, HelpScreen display fix and help-document review |
| 0010 | 1.0.0 | LRCLIB lyrics + MusicBrainz cover art downloads with automatic retry; lyrics display overhaul (fixed-position current line, font-size tiers, live fullscreen view); a project-wide title-hiding-behind-background bug found and fixed on all eight screens; MediaPlayer3 branding + clock; a real Settings freeze fixed, plus a multi-round virtual-keyboard/hint-bar fix; Radio's own default language/country settable from Internet Radio itself; a real "unlimited for own language" bug fixed; Swedish/German/Spanish translations; unified MainScreen OK menu; known issue: Bold-font text may not render on OpenPLi |
| 0010 | 1.1.0 | Test Skin (a writable, user-customizable skin) and Vintage Radio (a new permanent skin choice) added, both sharing a consistent colour scheme, hint bar and scrollbar styling across every screen; standard Enigma2 button conventions adopted throughout (native HELP guide, consistent EPG/INFO behaviour, colour-button shortcuts, simplified translation setup following the receiver's own system language); Finnish translations for both help systems; a real silent-playback bug found and fixed; playlists/favorites/radio database no longer silently lost on some reboots; Radio station limit raised to 100,000; known issue: HELP opens this app's own Information screen instead of the native guide on OpenATV 8.0.0-beta specifically, confirmed a platform limitation |
| 0010 | 1.2.0 | Light/Dark gained a two-row hint bar (separating OK/MENU/EPG-INFO/HELP/EXIT text from the colour-action buttons), adopted from an experimental "System Skin" that was then retired as a separate choice; two new settings (show/hide that text row, auto-play the previous Internet Radio channel on selection); Internet Radio search/browsing made much faster via proper indexed lookups, with SQLite now a hard dependency and a graceful fallback; Main Menu removed (MENU opens Settings directly), GREEN/RED colour-button reassignments; a real settings-revert-on-restart bug fixed; a real GREEN-label translation gap, a MainScreen background aspect-ratio bug, an uninstall-leaves-files-behind bug, an icon-widget crash, and a packaging bug (plugin not listed in Enigma2's own Remove Extensions screen) all found and fixed; known issue: HELP on OpenATV 8.0.0-beta unchanged, still a confirmed platform limitation |
| 0010 | 1.3.0 | Podcasts completed (popular podcasts, language choice and filter, search up to 1000 results with a settings limit, result counts, remembered last result, episode descriptions on the main screen with fullscreen view); Information panel follows the best available information when the track or station changes; podcast seek freeze fixed (debounced network seeks); the CH+/CH- column-drift bug fixed in Internet Radio, the file Browser, the Music Library and Playlists; faster unfiltered Internet Radio browsing; Edit playlist in the main player's RED query; Vintage Radio's non-main screens got the two-row hint bar; OpenPLI Bold-font text fixed; known issues: HELP and EXIT behaviour on OpenATV 8.0.0-beta (platform differences) |

---

# Updating the Changelog

The changelog shall be updated:

- Whenever functionality is added.
- Whenever behaviour changes.
- Whenever bugs are fixed.
- Before every public build.
- Before every release.

Entries should be concise, accurate and written in chronological order.

---

# Guidelines

The changelog is intended for both users and developers.

Implementation details belong in technical documentation.

Only user-visible or architecturally significant changes should be
recorded here.

Minor refactoring without behavioural changes does not normally require
a changelog entry.

---

# End of File
