SUMMARY = "MediaPlayer3 - A modern audio player for Enigma2 receivers"
DESCRIPTION = "A feature-rich media player for Enigma2 receivers, supporting local audio files, internet radio, podcasts, playlists, and Finnish radio EPG."
AUTHOR = "onni-k"
LICENSE = "GPL-3.0-or-later"
LIC_FILES_CHKSUM = "file://LICENSE;md5=1ebbd3e34237af26da5dc08a4e440464"

HOMEPAGE = "https://github.com/onni-k/mediaplayer3"
BUGTRACKER = "https://github.com/onni-k/mediaplayer3/issues"

PV = "1.6.000"
PR = "r0"

SRC_URI = "git://github.com/onni-k/mediaplayer3.git;branch=main;protocol=https"
SRCREV = "${AUTOREV}"

S = "${WORKDIR}/git"

# MediaPlayer3 is pure Python plus gettext translation compilation --
# both architecture-independent, so this still builds once for all
# architectures.
inherit allarch

# 1.6.000: public release: Jukebox skin, 10-band equalizer, Polish/French/Italian/Portuguese translations (see docs/CHANGELOG.md).
# 1.5.016: STOP then PLAY after radio -> local music/podcast no longer restarts the radio station.
# 1.5.015: Polish translation (po/pl.po); one old text added to fi, fr, it, pt.
# 1.5.014: equalizer editor: GREEN saves the gains as the "Custom (saved)" preset.
# 1.5.013: equalizer editor: band rows are selection lists (-12..+12 dB) so LEFT/RIGHT changes them.
# 1.5.012: equalizer test build (was 1.6.000/1.6.001): GStreamer on a worker thread, BLUE in Settings opens the equalizer. 1.6 follows after device testing.
# 1.5.011: selected-row colour in Settings (all skins) and the Jukebox main screen playlist.
# 1.5.010: Jukebox list background slightly darker than the panel.
# 1.5.009: Jukebox look (pictures and colours) on every screen.
# 1.5.008: new "Jukebox" skin choice (copy of the Test Skin jukebox design).
# 1.5.007: postrm no longer deletes the plugin directory on an upgrade (see pkg_postrm below).
# 1.5.006: Test Skin jukebox: Player title and clock plate moved to the corners.
# 1.5.005: Test Skin: jukebox design of the main screen (no packaging change).
# 1.5.004: radio region from the time zone also works without SQLite; offer to install python3-sqlite3.
# 1.5.003: Swedish, German and Spanish catalogs completed (149 texts each); vintage_radio hint row layout.
# 1.5.002: French, Italian and Portuguese translations (po/fr.po, it.po, pt.po; picked up by the do_compile loop).
# 1.5.001: fix in the fullscreen lyrics view (no packaging change).
# 1.5.000: public release of the 1.4.001-1.4.012 test series.
# Recipe changes in this revision (r1): new override syntax (":${PN}", required by
# Yocto 3.4+/Honister and later; older branches need the "_${PN}" form), explicit
# python3 module RDEPENDS for what the code imports (gzip, xml.etree, json, urllib,
# subprocess, threading ...), all po/*.po files compiled, __pycache__ removed from the
# package, optional python3-numpy and ffmpeg/gstreamer as RRECOMMENDS.
# 1.4.004: faster FFT (optional numpy).
# 1.4.003: song identification uses the pure Python Chromaprint port
# (chromaprint_py.py); the compiled fpraw tools are optional and not part of the
# source tree, so this allarch recipe packages no binaries.

# Round 135, per direct programmer feedback ("*.mo files should not be
# in the repo. These are added by the bitbake recipe. *.po files
# should not be shipped. They should be in 'po' folder in the root of
# the repo."): compiles each committed po/<lang>.po source into the
# .mo file Python's own gettext module actually loads at runtime
# (resources/locale/<lang>/LC_MESSAGES/MediaPlayer3.mo -- see
# localization.py's own LOCALE_PATH). Runs before do_install()'s own
# "cp -r ${S}/src/*" below, so the compiled .mo files are already in
# place inside ${S}/src by the time that copy happens; po/ itself,
# living outside src/, is never touched by that copy and so is never
# shipped in the installed package.
do_compile() {
    for pofile in ${S}/po/*.po; do
        lang=$(basename ${pofile} .po)
        install -d ${S}/src/resources/locale/${lang}/LC_MESSAGES
        msgfmt ${pofile} -o ${S}/src/resources/locale/${lang}/LC_MESSAGES/MediaPlayer3.mo
    done
}

DEPENDS += "gettext-native"

# Install Python files to Enigma2 plugin directory
do_install() {
    install -d ${D}/usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3
    cp -r ${S}/src/* ${D}/usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3/
    find ${D}/usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3 -name __pycache__ -type d -exec rm -rf {} +
}

# Package dependencies
#
# Round 201, upgraded from round 200's RRECOMMENDS: a real device log
# confirmed a receiver (OpenViX) whose Python build genuinely lacks
# sqlite3, and RRECOMMENDS turned out to be too weak in practice --
# the user's own installed build never got it pulled in at all. A real
# published installer for another Enigma2 plugin targeting this same
# "Opensource" image family (MultiStalker Pro, github.com/biko-73/
# Multi-Stalker, pro/installer.sh) was checked directly and confirmed
# "python3-sqlite3" is a real, resolvable opkg package name on these
# feeds -- so this is now a hard RDEPENDS. compatibility.py's own
# hasSqlite3() check, and InternetRadioManager's fallback to the
# slower (but self-contained) round-198 JSONL implementation, are kept
# regardless: they also cover a manually-copied install (bypassing
# opkg's own dependency resolution entirely) or any receiver feed that
# doesn't have this package for whatever reason. Round 201 also added
# an in-app "Install SQLite support" menu action (RadioBrowserScreen,
# InternetRadioManager.installSqliteSupport()) as a lower-friction path
# for anyone already running an older build from before this line
# existed, without needing to reinstall the whole plugin.
RDEPENDS:${PN} = "python3-core enigma2 python3-sqlite3 python3-json python3-xml \
    python3-compression python3-netclient python3-threading python3-subprocess \
    python3-shell python3-html python3-email python3-datetime"

# Optional: python3-numpy speeds up song identification (pure Python fallback exists);
# gstreamer/ffmpeg tools are used for recording and stream probing when present.
RRECOMMENDS:${PN} = "python3-numpy python3-pygobject gstreamer1.0-plugins-good-equalizer"

# MediaPlayer3 uses only the Python standard library (numpy optional).
RPROVIDES:${PN} = "mediaplayer3"

# Changelog and documentation
FILES:${PN} += "/usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3/*"

# Round 188, per direct user report and a direct diff against the
# user's own kept copy of the 1.1.000 public release .ipk
# (mediaplayer3_1.1.000_all.ipk): removing the plugin via opkg had
# stopped deleting its install directory sometime after 1.0.000/
# 1.1.000. opkg only ever removes the individual files it itself
# tracked from a package -- files created at runtime (Python's own
# __pycache__/*.pyc, compiled the first time each module actually
# runs) are invisible to it, so the directory is never empty at
# removal time and gets left behind along with them. This was already
# solved once, in round 23 (see docs/Claude_notes_build0010.txt) --
# extracting the user's 1.1.000 .ipk directly (ar x, tar xzf
# control.tar.gz) confirms it shipped a postrm doing exactly this:
#     #!/bin/sh
#     rm -rf /usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3
#     exit 0
# But that postrm was only ever added to this project's own manual
# .ipk-packaging process for that one delivered build, never to THIS
# recipe -- so any build produced through the real bitbake/GitHub CI
# pipeline never had it in the first place, and the manual packaging
# process used for every test build since 1.1.000 lost it entirely
# (confirmed: the current session's own ipkbuild/control/ directory
# contains only a "control" file, no "postrm"). Restoring the same
# fix here, as pkg_postrm:${PN}, so a bitbake-built package gets it
# baked in automatically; the manual packaging process used for this
# project's own test builds needs the same file added by hand
# alongside "control" every time until/unless it goes through this
# recipe instead.
# 1.5.007: NEVER "rm -rf" the directory here: opkg runs the OLD package's postrm after it has unpacked the new
# files on an upgrade, so that wiped the freshly installed plugin. Only runtime leftovers (__pycache__) and
# then empty directories (bottom up) are removed.
pkg_postrm:${PN} () {
    D=/usr/lib/enigma2/python/Plugins/Extensions/MediaPlayer3
    find "$D" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null
    find "$D" -depth -type d -exec rmdir {} \; 2>/dev/null
    exit 0
}
