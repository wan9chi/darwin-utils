"""The tools in the binary, and how each one is compiled.

Sources and defines follow the target of the same name in the project's Xcode
project.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"
APPLE = VENDOR / "apple"


@dataclass
class Tool:
    dir: Path
    # Relative to `dir`, or the absolute path of a file of ours.
    sources: List[str]
    names: List[str]
    flags: List[str] = field(default_factory=list)
    # In patches/, applied to a copy of `dir`'s parent.
    patch: Optional[str] = None


def _apple(project, name, sources=None, names=None, flags=(), patch=None):
    return name, Tool(
        dir=APPLE / project / name,
        sources=(sources or f"{name}.c").split(),
        names=(names or name).split(),
        flags=list(flags),
        patch=patch,
    )


def _include(header):
    """Includes a header of ours ahead of a tool's source."""
    return f"-include{ROOT / 'compat' / header}"


def _source_version(project):
    """`199` for `text_cmds-199`: what Apple's builds call the project's version."""
    release = json.loads((APPLE / "release.json").read_text())
    return release["projects"][project]["tag"][len(project) + 1 :]


# Its tar is the only tool that uses it, and macOS lacks the header.
LIBARCHIVE_SOURCES = sorted(
    f"libarchive/{path.name}"
    for path in (APPLE / "libarchive" / "libarchive" / "libarchive").glob("*.c")
    if not re.search(r"windows|freebsd|linux|sunos|_mac\.c|_hooks\.c|_check_entitlement\.c", path.name)
)

TOOLS = dict(
    [
        _apple("adv_cmds", "stty", "cchar.c gfmt.c key.c modes.c print.c stty.c util.c"),
        _apple("adv_cmds", "tty"),
        _apple("file_cmds", "chmod", "chmod.c chmod_acl.c"),
        # Its other name, chown, is in /usr/sbin.
        _apple("file_cmds", "chown", names="chgrp"),
        _apple("file_cmds", "cksum", "cksum.c crc.c crc32.c print.c sum1.c sum2.c", "cksum sum"),
        _apple("file_cmds", "cp", "cp.c utils.c", flags=[_include("mknodat.h")], patch="cp.patch"),
        _apple("file_cmds", "dd", "args.c conv.c conv_tab.c dd.c misc.c position.c"),
        _apple("file_cmds", "df"),
        _apple("file_cmds", "du"),
        _apple("file_cmds", "install", "xinstall.c"),
        _apple("file_cmds", "ln", names="ln link"),
        _apple("file_cmds", "ls", "cmp.c ls.c print.c util.c", flags=["-DCOLORLS"], patch="ls.patch"),
        _apple("file_cmds", "mkdir"),
        _apple("file_cmds", "mkfifo"),
        _apple("file_cmds", "mknod", "mknod.c pack_dev.c", flags=["-DHAVE_NBTOOL_CONFIG_H=0"]),
        _apple("file_cmds", "mv", patch="mv.patch"),
        _apple("file_cmds", "pathchk"),
        _apple("file_cmds", "rm", names="rm unlink"),
        _apple("file_cmds", "rmdir"),
        _apple("file_cmds", "stat", names="stat readlink", flags=["-DHAVE_CONFIG_H=0"]),
        _apple("file_cmds", "touch"),
        _apple("file_cmds", "truncate"),
        _apple("misc_cmds", "tsort"),
        _apple("shell_cmds", "basename"),
        _apple("shell_cmds", "date", "date.c vary.c", patch="date.patch"),
        _apple("shell_cmds", "dirname"),
        _apple("shell_cmds", "echo"),
        _apple("shell_cmds", "env", "env.c envopts.c"),
        _apple("shell_cmds", "expr", "expr.y", flags=["-fwrapv"]),
        _apple("shell_cmds", "false"),
        _apple(
            "shell_cmds",
            "find",
            "find.c function.c getdate.y ls.c main.c misc.c operator.c option.c",
        ),
        _apple(
            "shell_cmds",
            "hexdump",
            "conv.c display.c hexdump.c hexsyntax.c odsyntax.c parse.c",
            "od",
        ),
        _apple("shell_cmds", "hostname"),
        _apple("shell_cmds", "id", names="id groups whoami", flags=["-DUSE_BSM_AUDIT"], patch="id.patch"),
        _apple("shell_cmds", "kill"),
        _apple("shell_cmds", "logname"),
        _apple("shell_cmds", "mktemp"),
        _apple("shell_cmds", "nice"),
        _apple("shell_cmds", "nohup", patch="nohup.patch"),
        _apple("shell_cmds", "printenv"),
        _apple("shell_cmds", "printf"),
        _apple("shell_cmds", "pwd"),
        _apple("shell_cmds", "realpath"),
        _apple("shell_cmds", "seq"),
        _apple("shell_cmds", "sleep"),
        _apple("shell_cmds", "stdbuf"),
        _apple("shell_cmds", "tee"),
        _apple("shell_cmds", "test", names="test ["),
        _apple("shell_cmds", "true"),
        _apple("shell_cmds", "uname"),
        _apple("shell_cmds", "users", "users.cc"),
        _apple("shell_cmds", "who", flags=["-D_UTMPX_COMPAT", "-DSUPPORT_UTMPX"]),
        _apple("shell_cmds", "xargs", "strnsubst.c xargs.c"),
        _apple("shell_cmds", "yes"),
        _apple("system_cmds", "sync"),
        _apple(
            "text_cmds",
            "bintrans",
            "apple_base64.c bintrans.c qp.c uudecode.c uuencode.c",
            "base64",
        ),
        _apple("text_cmds", "cat"),
        _apple("text_cmds", "comm"),
        _apple("text_cmds", "csplit"),
        _apple("text_cmds", "cut"),
        _apple("text_cmds", "expand"),
        _apple("text_cmds", "fmt"),
        _apple("text_cmds", "fold"),
        _apple(
            "text_cmds",
            "grep",
            "file.c grep.c queue.c util.c",
            "grep egrep fgrep zgrep zegrep zfgrep bzgrep bzegrep bzfgrep",
        ),
        _apple("text_cmds", "head"),
        _apple("text_cmds", "join"),
        _apple(
            "text_cmds",
            "md5",
            names=(
                "md5 sha1 sha224 sha256 sha384 sha512"
                " md5sum sha1sum sha224sum sha256sum sha384sum sha512sum"
            ),
        ),
        _apple("text_cmds", "nl"),
        _apple("text_cmds", "paste"),
        _apple("text_cmds", "pr", "egetopt.c pr.c"),
        _apple("text_cmds", "sed", "compile.c main.c misc.c process.c"),
        _apple(
            "text_cmds",
            "sort",
            "bwstring.c coll.c file.c mem.c radixsort.c sort.c vsort.c",
            flags=[
                f'-DSORT_VERSION="{_source_version("text_cmds")}"',
                "-DWITHOUT_NLS",
                "-DSORT_THREADS",
            ],
        ),
        _apple("text_cmds", "split", patch="split.patch"),
        _apple("text_cmds", "tail", "forward.c misc.c read.c reverse.c tail.c"),
        _apple("text_cmds", "tr", "cmap.c cset.c str.c tr.c", patch="tr.patch"),
        _apple("text_cmds", "unexpand"),
        _apple("text_cmds", "uniq"),
        _apple("text_cmds", "wc"),
        (
            "awk",
            Tool(
                dir=APPLE / "awk" / "src",
                sources="awkgram.tab.c b.c lex.c lib.c main.c parse.c proctab.c run.c tran.c".split(),
                names=["awk"],
                patch="awk.patch",
            ),
        ),
        (
            "less",
            Tool(
                dir=APPLE / "less" / "less",
                sources=(
                    "brac.c ch.c charset.c cmdbuf.c command.c cvt.c decode.c edit.c evar.c"
                    " filename.c forwback.c help.c ifile.c input.c jump.c lesskey_parse.c line.c"
                    " linenum.c lsystem.c main.c mark.c optfunc.c option.c opttbl.c os.c output.c"
                    " pattern.c position.c prompt.c screen.c search.c signal.c tags.c ttyin.c"
                    " version.c xbuf.c"
                ).split(),
                names=["more"],
                flags=[
                    f"-I{APPLE / 'less'}",
                    '-DSYSDIR="/etc"',
                    '-DBINDIR="/usr/bin"',
                ],
            ),
        ),
        (
            # Not the project's other directory, rsync, which is under the GPL.
            "rsync",
            Tool(
                dir=APPLE / "rsync" / "openrsync",
                sources=(
                    "batch.c blocks.c cleanup.c client.c compats.c copy.c daemon.c daemon_cfg.c"
                    " daemon_misc.c downloader.c fargs.c flist.c fmap.c hardlinks.c hash.c ids.c io.c"
                    " log.c main.c misc.c mkpath.c mktemp.c platform.c receiver.c rmatch.c rules.c"
                    " sender.c server.c session.c socket.c strmode.c symlinks.c uploader.c"
                    # An old zlib, changed for rsync's protocol.
                    " zlib/adler32.c zlib/compress.c zlib/crc32.c zlib/deflate.c zlib/inffast.c"
                    " zlib/inflate.c zlib/inftrees.c zlib/trees.c zlib/zutil.c"
                ).split(),
                names=["rsync"],
                # First, because rsync's md4.h includes another <md4.h>.
                flags=[
                    f"-I{ROOT / 'compat'}",
                    _include("mknodat.h"),
                    _include("resolve_beneath.h"),
                ],
            ),
        ),
        (
            "tar",
            Tool(
                dir=APPLE / "libarchive" / "libarchive",
                sources=(
                    "tar/creation_set.c tar/bsdtar.c tar/cmdline.c tar/read.c tar/subst.c tar/util.c"
                    " tar/write.c libarchive_fe/err.c libarchive_fe/passphrase.c"
                    " libarchive_fe/line_reader.c"
                ).split()
                + LIBARCHIVE_SOURCES,
                names=["tar", "bsdtar"],
                flags=[
                    '-DPLATFORM_CONFIG_H="config.h"',
                    f"-I{APPLE / 'libarchive'}",
                    f"-I{APPLE / 'libarchive' / 'libarchive' / 'libarchive'}",
                    f"-I{APPLE / 'libarchive' / 'libarchive' / 'libarchive_fe'}",
                    "-iwithsysroot/usr/include/libxml2",
                    # These two headers of Apple's guard against a second
                    # inclusion. As if they were already included, tar has no
                    # quarantine support, and doesn't ask its entitlements,
                    # which it doesn't have, for the formats it may read.
                    "-DARCHIVE_MAC_H",
                    "-Darchive_check_entitlement_h",
                    "-Darchive_allow_entitlement_format(name)=1",
                    "-Darchive_allow_entitlement_filter(name)=1",
                    "-Darchive_entitlement_cleanup()=((void)0)",
                    # `tar -xO` pads its output up to an offset that some
                    # formats leave unset at the end of a file.
                    "-ftrivial-auto-var-init=zero",
                    _include("mknodat.h"),
                ],
            ),
        ),
        (
            # Without the flags that zip's configure would add for a feature
            # that Apple's build lacks, such as Unicode names in archives.
            "zip",
            Tool(
                dir=APPLE / "zip" / "zip" / "zip30",
                sources=(
                    "zip.c zipfile.c zipup.c fileio.c util.c globals.c crypt.c ttyio.c unix/unix.c"
                    " crc32.c zbz2err.c deflate.c trees.c"
                ).split(),
                names=["zip"],
                flags=["-DUNIX", "-DLARGE_FILE_SUPPORT", "-DHAVE_DIRENT_H", "-DHAVE_TERMIOS_H"],
            ),
        ),
        (
            "unzip",
            Tool(
                dir=APPLE / "zip" / "unzip" / "unzip60",
                sources=(
                    "unzip.c crc32.c crypt.c envargs.c explode.c extract.c fileio.c globals.c"
                    " inflate.c list.c process.c ttyio.c ubz2err.c unreduce.c unshrink.c"
                    " zipinfo.c unix/unix.c"
                ).split()
                # In place of match.c, part of which may not be sold.
                + [str(ROOT / "compat" / "unzip_match.c")],
                names=["unzip", "zipinfo"],
                flags=[
                    "-DUNIX",
                    "-DBSD",
                    "-DLARGE_FILE_SUPPORT",
                    _include("resolve_beneath.h"),
                ],
            ),
        ),
    ]
)

NAMES = sorted(name for tool in TOOLS.values() for name in tool.names)

# Statically linked, because macOS 11 doesn't have them.
LIBXO_SOURCES = ["libxo.c", "xo_encoder.c", "xo_syslog.c"]
# macOS has these two, but Apple only publishes their header with the source.
LIBUTIL_SOURCES = ["expand_number.c", "humanize_number.c"]
LIBMD_DIGESTS = {"md5": 16, "sha1": 20, "sha224": 28, "sha256": 32, "sha384": 48, "sha512": 64}
