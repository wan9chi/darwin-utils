"""Results that don't depend on the macOS version the tests run on."""

import base64
import os
import stat
import subprocess
import zipfile

from support import ToolTest

# libarchive's test_read_format_rar5_symlink.rar
RAR = """
UmFyIRoHAQAzkrXlCgEFBgAFAQGAgACEvYyuHgIChQAGhQCkgwI4jbdcIReTfYBAAQhmaWxlLnR4dDEyMzQKYxpT
OS0CAw0ABgjtwwJXjbdcAAAAAIBAAQtzeW1saW5rLnR4dAwFAQAIZmlsZS50eHSOuvx1JAIDCAAGA+3DAkmWt1wA
AAAAgEABB2RpcmxpbmsHBQEBA2RpcqP/f8YXAgIABwDtgwFGlrdcAAAAAIAAAQNkaXIdd1ZRAwUEAA==
"""


class ToolsTest(ToolTest):
    def check(self, binary, *argv, stdout="", code=0, **kwargs):
        result = self.run_tool(binary, *argv, **kwargs)
        self.assertEqual((result.stdout, result.returncode), (stdout, code), result.stderr)

    def test_text(self):
        self.write("data.txt", "b 2\na 1\nc 3\n")
        for binary in self.each_binary():
            self.check(binary, "sort", "data.txt", stdout="a 1\nb 2\nc 3\n")
            self.check(binary, "grep", "-n", "a", "data.txt", stdout="2:a 1\n")
            self.check(binary, "egrep", "a|b", "data.txt", stdout="b 2\na 1\n")
            self.check(binary, "fgrep", "zz", "data.txt", code=1)
            self.check(binary, "sed", "-E", r"s/([a-z]) ([0-9])/\2\1/", "data.txt", stdout="2b\n1a\n3c\n")
            self.check(binary, "awk", "{ s += $2 } END { print s }", "data.txt", stdout="6\n")
            self.check(binary, "wc", "-l", "data.txt", stdout="       3 data.txt\n")
            self.check(binary, "tail", "-r", "data.txt", stdout="c 3\na 1\nb 2\n")
            self.check(binary, "more", "data.txt", stdout="b 2\na 1\nc 3\n")
            self.check(binary, "tr", "a-z", "A-Z", input="abc\n", stdout="ABC\n")

    def test_macos_flags(self):
        self.write("data.txt", "x\n")
        for binary in self.each_binary():
            self.check(binary, "date", "-r", "0", "+%Y", stdout="1970\n")
            self.check(binary, "date", "-j", "-v+1d", "-f", "%Y-%m-%d", "2026-02-28", "+%m-%d", stdout="03-01\n")
            self.check(binary, "stat", "-f", "%z", "data.txt", stdout="2\n")
            self.check(binary, "sed", "-i", "", "s/x/x/", "data.txt")
            result = self.run_tool(binary, "mktemp", "-t", "foo", env={"TMPDIR": str(self.dir)})
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_acl_names(self):
        path = str(self.write("data.txt", "x\n"))
        for binary in self.each_binary():
            for entry in ["group:everyone deny delete", "user:root allow read"]:
                self.check(binary, "chmod", "+a", entry, path)
            listed = self.run_tool(binary, "ls", "-le", path).stdout
            self.assertIn(": group:everyone deny delete\n", listed)
            self.assertIn(": user:root allow read\n", listed)
            self.check(binary, "chmod", "-N", path)

    def test_equivalence_classes(self):
        for binary in self.each_binary():
            self.check(binary, "tr", "[=a=]", "x", input="aAb\u00e0B\n", stdout="xxbxB\n")
            self.check(binary, "awk", '{ gsub(/[[=a=]]/, "x") } 1', input="aAb\u00e0B\n", stdout="xxbxB\n")
            self.check(binary, "tr", "[=a=]", "x", input="aAb\n", stdout="xAb\n", env={"LC_ALL": "C"})

    def test_digests(self):
        self.write("data.txt", "x\n")
        expected = {
            "md5sum": "401b30e3b8b5d629635a5c613cdb7919",
            "sha1sum": "6fcf9dfbd479ed82697fee719b9f8c610a11ff2a",
            "sha256sum": "73cb3858a687a8494ca3323053016282f3dad39d42cf62ca4e79dda2aac7d9ac",
        }
        for binary in self.each_binary():
            for name, digest in expected.items():
                self.check(binary, name, "data.txt", stdout=f"{digest}  data.txt\n")
                self.check(binary, name[:-3], "-q", "data.txt", stdout=f"{digest}\n")

    def test_df_percent(self):
        # libxo 2.1 and later print two percent signs.
        for binary in self.each_binary():
            result = self.run_tool(binary, "df", "/")
            self.assertRegex(result.stdout, r"\d% ")
            self.assertNotIn("%%", result.stdout)

    def test_launchers(self):
        self.write("d/a.txt", "a\n")
        for binary in self.each_binary():
            self.check(binary, "xargs", "echo", "x", input="1 2\n", stdout="x 1 2\n")
            self.check(binary, "find", "d", "-name", "*.txt", "-exec", "cat", "{}", ";", stdout="a\n")
            self.check(binary, "env", "-i", "A=1", "/usr/bin/env", stdout="A=1\n")
            self.check(binary, "nice", "sh", "-c", "exit 3", code=3)
            self.check(binary, "nohup", "echo", "hi", stdout="hi\n")

    def test_copies_directories(self):
        self.write("from/sub/file.txt", "x\n")
        os.symlink("file.txt", self.dir / "from/sub/link")
        os.mkfifo(self.dir / "from/sub/fifo", 0o640)
        for binary in self.each_binary():
            to = self.dir / f"to-{binary.parent.name}"
            self.check(binary, "cp", "-Rp", "from", str(to))
            self.assertEqual((to / "sub/file.txt").read_text(), "x\n")
            self.assertEqual(os.readlink(to / "sub/link"), "file.txt")
            mode = os.lstat(to / "sub/fifo").st_mode
            self.assertTrue(stat.S_ISFIFO(mode))
            self.assertEqual(stat.S_IMODE(mode), 0o640)

    def test_changes_files(self):
        for binary in self.each_binary():
            self.write("a", "x\n")
            self.check(binary, "install", "-m", "600", "a", "b")
            self.assertEqual(stat.S_IMODE(os.stat(self.dir / "b").st_mode), 0o600)
            self.check(binary, "mv", "b", "c")
            self.check(binary, "ln", "-sf", "c", "d")
            self.check(binary, "readlink", "d", stdout="c\n")
            self.check(binary, "mkdir", "-p", "e/f")
            self.check(binary, "touch", "e/f/g")
            self.check(binary, "chmod", "755", "c")
            self.check(binary, "unlink", "d")
            self.check(binary, "rm", "-rf", "a", "c", "e")
            self.assertEqual(os.listdir(self.dir), [])

    def test_archives_zip(self):
        self.write("in/a.txt", "a\n" * 100)
        os.symlink("a.txt", self.dir / "in/link")
        for binary in self.each_binary():
            name = f"{binary.parent.name}.zip"
            self.check(binary, "zip", "-qry", name, "in")
            with zipfile.ZipFile(self.dir / name) as archive:
                self.assertEqual(sorted(archive.namelist()), ["in/", "in/a.txt", "in/link"])
                self.assertEqual(archive.read("in/a.txt"), b"a\n" * 100)
                self.assertEqual(archive.read("in/link"), b"a.txt")
            self.check(binary, "unzip", "-q", name, "-d", binary.parent.name)
            self.assertEqual((self.dir / binary.parent.name / "in/a.txt").read_text(), "a\n" * 100)
            self.assertEqual(os.readlink(self.dir / binary.parent.name / "in/link"), "a.txt")

    def test_unzip_patterns(self):
        names = ["a.txt", "b.TXT", "d/c.txt", "d/x-y", "d/z[1]"]
        with zipfile.ZipFile(self.dir / "in.zip", "w") as archive:
            for name in names:
                archive.writestr(name, "")
        for binary in self.each_binary():
            for patterns, expected in {
                ("*.txt",): ["a.txt", "d/c.txt"],
                ("-C", "*.txt"): ["a.txt", "b.TXT", "d/c.txt"],
                ("?.*",): ["a.txt", "b.TXT"],
                ("[!a-c]*",): ["d/c.txt", "d/x-y", "d/z[1]"],
                ("d/[x-z]*",): ["d/x-y", "d/z[1]"],
                ("d/z\\[1\\]",): ["d/z[1]"],
                ("*", "-x", "d/*"): ["a.txt", "b.TXT"],
            }.items():
                options = [p for p in patterns if p == "-C"]
                rest = [p for p in patterns if p != "-C"]
                self.check(binary, "unzip", "-Z1", *options, "in.zip", *rest,
                           stdout="".join(f"{name}\n" for name in expected))

    def test_archives_tar(self):
        path = self.write("in/a.txt", "a\n" * 100)
        self.write("plain/a.txt", "a\n")
        # Otherwise the entry below would keep Python from deleting the files.
        self.addCleanup(subprocess.run, ["chmod", "-RN", self.dir], check=True)
        for command in (["chmod", "+a", "everyone deny delete", path], ["chflags", "hidden", path],
                        ["xattr", "-w", "user.test", "value", path], ["touch", "-t", "202601010000", path]):
            subprocess.run(command, check=True)
        # Longer than a path may be, so tar changes the directory on the way.
        deep = "/".join(["deep" * 50] * 6)
        for binary in self.each_binary():
            to = self.dir / binary.parent.name
            to.mkdir()
            for option in ("-z", "-j", "-J", "--format=cpio"):
                name = f"{to.name}{option}.tar"
                self.check(binary, "tar", "-cf", name, option, "in")
                listed = self.run_tool(binary, "tar", "-tf", name).stdout
                self.assertIn(listed, ("in/\nin/a.txt\n", "in\nin/a.txt\n"))
            self.check(binary, "tar", "-xpf", f"{to.name}-z.tar", "-C", str(to))
            for tool in (["ls", "-lOe"], ["xattr", "-p", "user.test"], ["cat"]):
                expected, actual = (
                    subprocess.run([*tool, "a.txt"], cwd=cwd, check=True, stdout=subprocess.PIPE).stdout
                    for cwd in (self.dir / "in", to / "in"))
                self.assertEqual(actual, expected)
            self.check(binary, "tar", "-cf", f"{to.name}.tar", "--no-mac-metadata",
                       "-s", f",^plain,{deep},", "plain/a.txt")
            self.check(binary, "tar", "-xf", f"{to.name}.tar", "-C", str(to))
            self.check(binary, "tar", "-xOf", f"{to.name}.tar", stdout="a\n")
            self.check(binary, "find", to.name, "-path", "*deep/a.txt", "-exec", "echo", "found", ";",
                       stdout="found\n")

    def test_extracts_rar_to_stdout(self):
        """Used to go on with gigabytes of zeros."""
        archive = self.dir / "test.rar"
        archive.write_bytes(base64.b64decode(RAR))
        for binary in self.each_binary():
            result = subprocess.run(
                ["/bin/sh", "-c", '"$0" tar -xOf "$1" 2>/dev/null | head -c 100', binary, archive],
                stdout=subprocess.PIPE, timeout=30)
            self.assertEqual(result.stdout, b"1234\n")

    def test_syncs_through_a_remote_shell(self):
        path = self.write("in/a.txt", "a\n" * 100)
        subprocess.run(["xattr", "-w", "user.test", "value", path], check=True)
        # Drops the host, and runs the command here.
        shell = self.write("shell", '#!/bin/sh\nshift\nexec "$@"\n')
        shell.chmod(0o755)
        for binary in self.each_binary():
            name = binary.parent.name
            for source, target in (("in/", f"host:{self.dir}/{name}"), (f"host:{self.dir}/{name}/", f"{name}2")):
                self.check(binary, "rsync", "-aEz", "-e", str(shell), source, target)
            self.assertEqual((self.dir / f"{name}2/a.txt").read_text(), "a\n" * 100)
            value = subprocess.run(["xattr", "-p", "user.test", self.dir / f"{name}2/a.txt"],
                                   check=True, stdout=subprocess.PIPE).stdout
            self.assertEqual(value, b"value\n")

    def test_moves_directories_to_another_volume(self):
        """mv runs /bin/cp and /bin/rm for that, which fspy replaces too."""
        library = self.build_library(r"""
            #include <errno.h>
            #include <stdarg.h>
            #include <stdio.h>
            #include <stdlib.h>
            #include <unistd.h>
            static int my_rename(const char *from, const char *to) { errno = EXDEV; return -1; }
            static int my_execl(const char *path, const char *arg0, ...) {
                char *argv[16] = {(char *)arg0};
                va_list ap;
                va_start(ap, arg0);
                for (int i = 1; i < 15 && (argv[i] = va_arg(ap, char *)) != NULL; i++) {}
                va_end(ap);
                return execv(getenv("REPLACEMENT"), argv);
            }
            __attribute__((used, section("__DATA,__interpose"))) static struct { void *new, *old; } interpose[] = {
                {my_rename, rename}, {my_execl, execl},
            };
        """)
        for binary in self.each_binary():
            self.write("from/sub/file.txt", "x\n")
            to = f"to-{binary.parent.name}"
            self.check(binary, "mv", "from", to, env={
                "DYLD_INSERT_LIBRARIES": library, "REPLACEMENT": str(binary)})
            self.assertEqual((self.dir / to / "sub/file.txt").read_text(), "x\n")
            self.assertFalse((self.dir / "from").exists())
