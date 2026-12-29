"""What the binary is linked with, and how it picks a tool."""

import re
import subprocess
import sys
from pathlib import Path

from support import ALL_BINARIES, ROOT, ToolTest

sys.path.insert(0, str(ROOT / "scripts"))
import tools  # noqa: E402

# In macOS 11.
SYSTEM_LIBRARIES = {
    "/usr/lib/libSystem.B.dylib",
    "/usr/lib/libbz2.1.0.dylib",
    "/usr/lib/libc++.1.dylib",
    "/usr/lib/libiconv.2.dylib",
    "/usr/lib/liblzma.5.dylib",
    "/usr/lib/libncurses.5.4.dylib",
    "/usr/lib/libresolv.9.dylib",
    "/usr/lib/libxml2.2.dylib",
    "/usr/lib/libz.1.dylib",
}
# Newer than macOS 11, so the code that calls them has to check first. And what
# that check itself imports, which depends on the version of Xcode.
GUARDED_IMPORTS = {"__availability_version_check", "_dispatch_once_f", "_mkfifoat", "_mknodat"}

# What the compiler and linker use by themselves.
UNDECLARED_IMPORTS = {
    "___bzero", "___chkstk_darwin", "____chkstk_darwin", "___stack_chk_fail", "___stack_chk_guard",
    "__availability_version_check", "dyld_stub_binder",
}


def output(*args):
    return subprocess.run([str(a) for a in args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True).stdout


class BinaryTest(ToolTest):
    def test_links_only_what_macos_11_has(self):
        for binary in ALL_BINARIES:
            with self.subTest(binary=binary.parent.name):
                libraries = {line.split()[0] for line in output("otool", "-L", binary).splitlines()[1:]}
                self.assertLessEqual(libraries, SYSTEM_LIBRARIES)
                self.assertRegex(output("otool", "-l", binary), r"minos 11\.0\n")
                weak = set(re.findall(r"weak external (\S+)", output("nm", "-m", "-u", binary)))
                self.assertLessEqual(weak, GUARDED_IMPORTS)

    def test_imports_only_public_symbols(self):
        """Undocumented ones could change or disappear in any macOS."""
        include = Path(output("xcrun", "--sdk", "macosx", "--show-sdk-path").strip(), "usr/include")
        declared = set()
        for header in include.rglob("*.h"):
            text = header.read_text(errors="replace")
            text = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.DOTALL)
            declared.update(re.findall(r"\w+", text))
        for binary in ALL_BINARIES:
            with self.subTest(binary=binary.parent.name):
                imports = re.findall(r"external (\S+) \(from (\S+)\)", output("nm", "-m", "-u", binary))
                self.assertTrue(imports)
                undeclared = {
                    symbol for symbol, library in imports
                    # Without suffixes such as $INODE64. libc++ is C++'s own.
                    if library != "libc++" and symbol.split("$")[0][1:] not in declared
                    # macOS has xz's library, but the SDK lacks its headers. They
                    # declare every function with this prefix that it exports.
                    and not (library == "liblzma" and symbol.startswith("_lzma_"))
                    # What the headers turn calls such as strcpy() into.
                    and not re.fullmatch(r"___\w+_chk", symbol)
                }
                self.assertLessEqual(undeclared, UNDECLARED_IMPORTS)

    def test_signature_allows_injection(self):
        for binary in ALL_BINARIES:
            with self.subTest(binary=binary.parent.name):
                output("codesign", "--verify", "--strict", binary)
                signature = output("codesign", "-dv", binary)
                self.assertIn("flags=0x2(adhoc)", signature)

    def test_lists_its_tools(self):
        for binary in self.each_binary():
            listed = output(binary, "--list").splitlines()
            self.assertEqual(listed, tools.NAMES)
            self.assertEqual(len(listed), len(set(listed)))

    def test_picks_the_tool(self):
        for binary in self.each_binary():
            for argv in (["/bin/echo", "hi"], ["echo", "hi"], [str(binary), "echo", "hi"]):
                result = subprocess.run(argv, executable=binary, stdout=subprocess.PIPE, text=True)
                self.assertEqual(result.stdout, "hi\n")
            for argv in ([str(binary)], [str(binary), "nonexistent"], ["anything", "echo", "hi"]):
                result = subprocess.run(argv, executable=binary, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL)
                self.assertEqual((result.returncode, result.stdout), (127, b""))

    def test_injected_library_sees_file_access(self):
        library = self.build_library("""
            #include <fcntl.h>
            #include <stdarg.h>
            #include <stdlib.h>
            #include <string.h>
            #include <sys/uio.h>
            int open_nocancel(const char *, int, ...) __asm("_open$NOCANCEL");
            int openat_nocancel(int, const char *, int, ...) __asm("_openat$NOCANCEL");
            static void report(const char *path) {
                // Not snprintf: libc also opens files while it holds its locale lock.
                struct iovec line[] = {{(void *)path, strlen(path)}, {"\\n", 1}};
                writev(atoi(getenv("TRACE_FD")), line, 2);
            }
            #define MODE va_list ap; va_start(ap, flags); int mode = va_arg(ap, int); va_end(ap)
            static int my_open(const char *p, int flags, ...) { MODE; report(p); return open(p, flags, mode); }
            static int my_openat(int d, const char *p, int flags, ...) { MODE; report(p); return openat(d, p, flags, mode); }
            static int my_open_nc(const char *p, int flags, ...) { MODE; report(p); return open_nocancel(p, flags, mode); }
            static int my_openat_nc(int d, const char *p, int flags, ...) { MODE; report(p); return openat_nocancel(d, p, flags, mode); }
            __attribute__((used, section("__DATA,__interpose"))) static struct { void *new, *old; } interpose[] = {
                {my_open, open}, {my_openat, openat}, {my_open_nc, open_nocancel}, {my_openat_nc, openat_nocancel},
            };
        """)
        self.write("in/data.txt", "x\n")
        commands = [
            ["cat", "in/data.txt"], ["grep", "-r", "x", "in"], ["sed", "-n", "p", "in/data.txt"],
            ["awk", "1", "in/data.txt"], ["sort", "in/data.txt"], ["head", "in/data.txt"],
            ["cp", "in/data.txt", "copy.txt"], ["sha256sum", "in/data.txt"], ["wc", "in/data.txt"],
            ["tar", "-cf", "data.tar", "in"], ["zip", "-qr", "data.zip", "in"], ["rsync", "-aI", "in", "to"],
        ]
        for binary in self.each_binary():
            for command in commands:
                with self.subTest(command=command), open(self.dir / "log", "w+") as log:
                    result = self.run_tool(binary, *command, pass_fds=[log.fileno()], env={
                        "DYLD_INSERT_LIBRARIES": library, "TRACE_FD": str(log.fileno())})
                    self.assertEqual(result.returncode, 0, result.stderr)
                    log.seek(0)
                    self.assertIn("data.txt", log.read())
