"""Runs the tools that we adapted to older versions as if on macOS 11.

A library makes the system calls behave as they do there: the kernel rejects
AT_RESOLVE_BENEATH, and the functions macOS 13 added are reported as missing.
"""

import os
import stat

from support import ToolTest

MACOS_11 = r"""
    #include <errno.h>
    #include <fcntl.h>
    #include <stdbool.h>
    #include <stdint.h>
    #include <stdio.h>
    #include <stdlib.h>
    #include <string.h>
    #include <sys/stat.h>
    #include <unistd.h>

    #ifndef AT_RESOLVE_BENEATH  /* SDKs before macOS 26 */
    #define AT_RESOLVE_BENEATH 0x2000
    #endif
    #define REJECT if (flags & AT_RESOLVE_BENEATH) { errno = EINVAL; return -1; }
    static int my_unlinkat(int d, const char *p, int flags) { REJECT return unlinkat(d, p, flags); }
    static int my_fchmodat(int d, const char *p, mode_t m, int flags) { REJECT return fchmodat(d, p, m, flags); }
    static int my_fchownat(int d, const char *p, uid_t u, gid_t g, int flags) { REJECT return fchownat(d, p, u, g, flags); }
    static int my_fstatat(int d, const char *p, struct stat *s, int flags) { REJECT return fstatat(d, p, s, flags); }
    static int my_linkat(int d, const char *p, int e, const char *q, int flags) { REJECT return linkat(d, p, e, q, flags); }
    static int my_faccessat(int d, const char *p, int mode, int flags) { REJECT return faccessat(d, p, mode, flags); }
    static int my_utimensat(int d, const char *p, const struct timespec t[2], int flags) { REJECT return utimensat(d, p, t, flags); }

    struct version { uint32_t platform, version; };
    extern bool _availability_version_check(uint32_t, struct version *);
    static bool my_check(uint32_t count, struct version *versions) {
        for (uint32_t i = 0; i < count; i++)
            if (versions[i].version > 0x000b0000) return false;
        return true;
    }
    /* Without the `::` that macOS 13 added. */
    static int my_getopt(int argc, char *const *argv, const char *options) {
        if (strstr(options, "::")) abort();
        return getopt(argc, argv, options);
    }
    static int my_mkfifoat(int d, const char *p, mode_t m) { abort(); }
    static int my_mknodat(int d, const char *p, mode_t m, dev_t v) { abort(); }

    __attribute__((used, section("__DATA,__interpose"))) static struct { void *new, *old; } interpose[] = {
        {my_unlinkat, unlinkat}, {my_fchmodat, fchmodat}, {my_fchownat, fchownat}, {my_fstatat, fstatat},
        {my_linkat, linkat}, {my_faccessat, faccessat}, {my_utimensat, utimensat}, {my_check, _availability_version_check},
        {my_mkfifoat, mkfifoat}, {my_mknodat, mknodat}, {my_getopt, getopt},
    };
"""


class OldMacosTest(ToolTest):
    def test_optional_arguments(self):
        env = {"DYLD_INSERT_LIBRARIES": self.build_library(MACOS_11)}
        self.write("data.txt", "1\n2\n3\n")
        for binary in self.each_binary():
            result = self.run_tool(binary, "split", "-2", "data.txt", binary.parent.name, env=env)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertEqual((self.dir / f"{binary.parent.name}aa").read_text(), "1\n2\n")
            for args, expected in ((["-I"], "1970-01-01\n"), (["-Ihours"], "1970-01-01T00+00:00\n")):
                result = self.run_tool(binary, "date", "-r", "0", *args, env=env)
                self.assertEqual(result.stdout, expected, result.stderr)

    def test_copies_directories(self):
        library = self.build_library(MACOS_11)
        self.write("from/sub/file.txt", "new\n")
        os.symlink("file.txt", self.dir / "from/sub/link")
        os.mkfifo(self.dir / "from/sub/fifo", 0o640)
        os.chmod(self.dir / "from/sub", 0o750)
        for binary in self.each_binary():
            to = self.dir / f"to-{binary.parent.name}"
            # The second time, everything exists and gets replaced.
            for _ in range(2):
                result = self.run_tool(binary, "cp", "-Rpf", "from/", str(to),
                                       env={"DYLD_INSERT_LIBRARIES": library})
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertEqual((to / "sub/file.txt").read_text(), "new\n")
                self.assertEqual(os.readlink(to / "sub/link"), "file.txt")
                self.assertEqual(stat.S_IMODE(os.stat(to / "sub").st_mode), 0o750)
                fifo = os.lstat(to / "sub/fifo").st_mode
                self.assertEqual((stat.S_ISFIFO(fifo), stat.S_IMODE(fifo)), (True, 0o640))

    def test_extracts_zip(self):
        library = self.build_library(MACOS_11)
        self.write("in/sub/file.txt", "new\n")
        os.symlink("sub/file.txt", self.dir / "in/link")
        for binary in self.each_binary():
            name = binary.parent.name
            env = {"DYLD_INSERT_LIBRARIES": library}
            result = self.run_tool(binary, "zip", "-qry", f"{name}.zip", "in", env=env)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            # The second time, everything exists and gets replaced.
            for option in ("-q", "-qo"):
                result = self.run_tool(binary, "unzip", option, f"{name}.zip", "-d", name, env=env)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertEqual((self.dir / name / "in/sub/file.txt").read_text(), "new\n")
                self.assertEqual(os.readlink(self.dir / name / "in/link"), "sub/file.txt")

    def test_extracts_tar(self):
        library = self.build_library(MACOS_11)
        self.write("in/sub/file.txt", "new\n")
        os.symlink("sub/file.txt", self.dir / "in/link")
        os.mkfifo(self.dir / "in/sub/fifo", 0o640)
        for binary in self.each_binary():
            to = self.dir / binary.parent.name
            to.mkdir()
            env = {"DYLD_INSERT_LIBRARIES": library}
            result = self.run_tool(binary, "tar", "-cf", f"{to}.tar", "--no-mac-metadata", "in", env=env)
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            for _ in range(2):
                result = self.run_tool(binary, "tar", "-xpf", f"{to}.tar", "-C", str(to), env=env)
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertEqual((to / "in/sub/file.txt").read_text(), "new\n")
                self.assertEqual(os.readlink(to / "in/link"), "sub/file.txt")
                fifo = os.lstat(to / "in/sub/fifo").st_mode
                self.assertEqual((stat.S_ISFIFO(fifo), stat.S_IMODE(fifo)), (True, 0o640))

    def test_syncs_directories(self):
        library = self.build_library(MACOS_11)
        self.write("in/sub/file.txt", "new\n")
        os.symlink("sub/file.txt", self.dir / "in/link")
        os.mkfifo(self.dir / "in/sub/fifo", 0o640)
        for binary in self.each_binary():
            to = self.dir / binary.parent.name
            self.write("in/a/b/c/file.txt", "1")
            for option in ("-a", "-aI"):
                result = self.run_tool(binary, "rsync", option, "in/", str(to),
                                       env={"DYLD_INSERT_LIBRARIES": library})
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                self.assertEqual((to / "sub/file.txt").read_text(), "new\n")
                self.assertEqual(os.readlink(to / "link"), "sub/file.txt")
                fifo = os.lstat(to / "sub/fifo").st_mode
                self.assertEqual((stat.S_ISFIFO(fifo), stat.S_IMODE(fifo)), (True, 0o640))
            self.write("in/a/b/c/file.txt", "22")
            result = self.run_tool(binary, "rsync", "-ab", f"--backup-dir={to}-old/x", "in/", str(to),
                                   env={"DYLD_INSERT_LIBRARIES": library})
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertEqual((to / "a/b/c/file.txt").read_text(), "22")
            self.assertEqual((self.dir / f"{to.name}-old/x/a/b/c/file.txt").read_text(), "1")
