import os
import platform
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYSTEM_DIRS = ("/bin", "/usr/bin", "/sbin")
MACOS = int(platform.mac_ver()[0].split(".")[0])
# As a task runner's child would see it, and the same on every machine.
ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "en_US.UTF-8", "TZ": "UTC"}


def _runs(binary):
    try:
        return subprocess.run([binary, "--list"], stdout=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


ALL_BINARIES = sorted(ROOT.glob("dist/*/darwin-utils"))
# x86_64 also runs on Apple silicon if Rosetta is installed.
BINARIES = [b for b in ALL_BINARIES if _runs(b)]
if not BINARIES:
    raise SystemExit("no binary to test; run scripts/build.py first")


def system_path(name):
    for directory in SYSTEM_DIRS:
        if os.path.exists(f"{directory}/{name}"):
            return f"{directory}/{name}"
    return None


class ToolTest(unittest.TestCase):
    """Runs each test in its own directory."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()

    def write(self, path, content):
        path = self.dir / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        return path

    def build_library(self, source):
        """Builds C into a library that DYLD_INSERT_LIBRARIES takes."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # Not through stdin, which only the first -arch would get.
        source_file, library = Path(tmp.name, "library.c"), Path(tmp.name, "library.dylib")
        source_file.write_text(source)
        subprocess.run(
            ["xcrun", "--sdk", "macosx", "clang", "-dynamiclib", "-arch", "arm64", "-arch", "x86_64",
             "-mmacosx-version-min=11.0", "-Wno-unguarded-availability-new", source_file, "-o", library],
            check=True)
        return str(library)

    def run_tool(self, binary, *argv, input="", env=None, cwd=None, **kwargs):
        """Runs argv as fspy does: with only the program replaced.

        A `binary` of None runs the system's own tool.
        """
        env = {**ENV, **(env or {})}
        if binary and argv[0] == "rsync":
            # It runs another rsync from the PATH, which fspy replaces too.
            env["PATH"] = f"{self.link_rsync(binary)}:{env['PATH']}"
        argv = [system_path(argv[0]) or f"/usr/bin/{argv[0]}", *argv[1:]]
        return subprocess.run(
            argv, executable=binary or argv[0], cwd=cwd or self.dir, input=input,
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, errors="replace", timeout=30, **kwargs)

    def link_rsync(self, binary):
        """A directory that has the binary as rsync."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.symlink(binary, Path(tmp.name, "rsync"))
        return tmp.name

    def each_binary(self):
        for binary in BINARIES:
            with self.subTest(binary=binary.parent.name):
                yield binary
