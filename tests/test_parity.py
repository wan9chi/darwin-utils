"""Compares with the tools of the macOS the tests run on."""

import gzip
import io
import os
import re
import stat
import tarfile
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor

from support import MACOS, ToolTest, system_path

# stat prints when a file last changed, which differs between two copies. So do
# tar's archives if they have extended attributes, or are in a few formats.
COMMANDS = """
[ 1 -eq 1 ]
awk {n+=length($0)}END{print(n,toupper($1))} data.txt
awk -version
awk {gsub(/[[=a=]]/,"x")}1 letters.txt
base64 -i data.txt
base64 -D -i data.b64
basename a/b.c .c
bzgrep v data.txt
cat -n data.txt
chgrp nonexistent-group data.txt
chmod u=rwx,go=x tree/x.txt
cksum data.txt
comm data.txt data2.txt
cp
cp -Rpv tree copy
csplit data.txt /a/
cut -dv -f2 data.txt
date -u -r 86400
date -r 0 -Iminutes
dd if=data.txt bs=1 count=3 status=none
dirname a/b/c
du -a tree
echo -n hi
egrep v(1|2) data.txt
env -i A=1 B=2 /usr/bin/env
expand data.txt
expr 3 + 4
expr abc : a\\(.\\)
false
fgrep -c v data.txt
find tree -type f -size -5k
find . -name *.txt -newer data.txt
fmt -w 10 data.txt
fold -w 2 data.txt
grep -P v data.txt
grep -rn --include=*.txt v tree
grep --version
groups
head -c 3 data.txt
hostname
id
id -Gn
id root
id -G _www
id -p
install -v -m 644 data.txt installed.txt
join data.txt data2.txt
kill -l
link data.txt hardlink
ln -sv data.txt symlink
logname
ls -la tree
ls -le@ tree
ls -lO tree
ls -R tree
ls -G tree
ls -lde /Users/Shared /Library
ls -len tree
ls nonexistent
md5 data.txt data2.txt
md5 -q -s hello
md5 -r data.txt
md5 -x
md5 -c 0123 data.txt
md5 nonexistent
md5sum data.txt
mkdir -pv new/dir
mkfifo -m 600 fifo
mktemp -d /nonexistent/dir
more data.txt
mv -v data2.txt moved.txt
nl data.txt
od -c data.txt
paste data.txt data2.txt
pathchk -p a:b
pr -t data.txt
printenv TZ
printf %05d\\n 42
pwd
readlink -f tree/../data.txt
realpath tree/../data.txt
rm -v tree/x.txt
rmdir tree
rsync -ai tree/ copy
rsync -aiz tree data.txt copy
rsync -rni --delete --exclude sub tree/ .
rsync -acR --delete --out-format %i,%n,%l,%M tree/sub/y.txt copy
rsync -ab --suffix .old --inplace data2.txt data.txt
rsync -am --include=y.txt --include=*/ --exclude=* . copy
rsync --list-only -r tree
rsync -aE --link-dest=../tree tree/ copy
rsync -a --chmod=u=rwx,go=x --partial --size-only tree copy
rsync -q nonexistent copy
rsync --nonexistent
rsync --version
rsync --help
sed -n $p data.txt
sed --help
seq -s, 1 5
sha1 -p
sha1sum data.txt
sha224 data.txt
sha224sum data.txt
sha256 data.txt
sha256sum --tag data.txt
sha384 data.txt
sha384sum data.txt
sha512 -qr data.txt
sha512sum data.txt
sleep 0
sort -k2 -r data.txt
split -l 1 data.txt part
split -2 data.txt part
stat /bin/ls
stat -x /bin/ls
stdbuf -o0 echo hi
stty -a
sum data.txt
sync
tail -n +2 data.txt
tar -cf out.tar --no-xattrs tree data.txt
tar -cvf out.tar --no-xattrs --exclude sub -C tree . -C .. data.txt
tar -czf out.tar.gz --no-xattrs --options gzip:!timestamp tree data.txt
tar -cjf out.tar.bz2 --no-xattrs tree
tar -cJf out.tar.xz --no-xattrs tree
tar -cf - --lzma --no-xattrs tree
tar -cZf - --no-xattrs tree
tar -cf - --uuencode --no-xattrs tree
tar -cf - --format ustar --uid 0 --gid 0 --uname u --gname g tree
tar -cf - --format gnutar -s ,tree,new, tree
tar -cf - --format cpio tree
tar -cf - --format newc @data.tar
tar -cf - --format zip @data.zip
tar -cf - --format 7zip @data.tar
tar -cf - --format shar tree
tar -cf - --format mtree --options mtree:all tree
tar -cf - @data.tar
tar -rf data.tar @data.zip
tar -tf data.tar
tar -tvf data.zip
tar -xvf data.tar
tar -xpkf data.tar --strip-components 1
tar -xf data.tar -C tree d/x.txt
tar -xOf data.tar d/x.txt
tar -x --hfsCompression -f data.tar
tar -xf data.zip
tar -xf data.txt
tar -xf nonexistent
tar -c
bsdtar -tf data.tar --fast-read d/x.txt
tee copy.txt
test -f data.txt
touch -t 202601010000 data.txt
tr a b
tr [=a=] x
tr -d [=S=]
true
truncate -s 5 data.txt
tsort data.txt
tty
uname -srnv
unexpand -a data.txt
uniq -c data.txt
unlink data.txt
unzip -o data.zip
unzip data.zip d/* -d new
unzip -l data.zip
unzip -l data.zip *.t?t -x [!d]*
unzip -p data.zip d/x.txt
unzip -t data.zip
unzip -Z data.zip
unzip data.txt
users
wc data.txt data2.txt
who
whoami
xargs -n1 echo
zgrep v data.txt.gz
zip -r out.zip . -x *.gz
zip -T -m out.zip data.txt
zip -0 -y -q -j - tree/x.txt data.txt
zip out.zip nonexistent
zip -h2
zipinfo -v data.zip
""".strip().splitlines()


def _zip():
    """An archive with every kind of file that zip stores.

    Without links that point outside of it, which macOS 27's unzip refuses.
    """
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, mode, content in [
            ("d/", stat.S_IFDIR | 0o750, b""),
            ("d/x.txt", stat.S_IFREG | 0o640, b"x\n" * 100),
            ("d/link", stat.S_IFLNK | 0o755, b"x.txt"),
            ("d/\u00e9.txt", stat.S_IFREG | 0o600, b"e\n"),
            ("../up.txt", stat.S_IFREG | 0o644, b"up\n"),
        ]:
            info = zipfile.ZipInfo(name, (2023, 11, 14, 22, 13, 20))
            info.create_system = 3
            info.external_attr = mode << 16
            info.compress_type = zipfile.ZIP_DEFLATED if len(content) > 10 else zipfile.ZIP_STORED
            archive.writestr(info, content)
    return data.getvalue()


def _tar():
    """An archive with every kind of file that doesn't take root to extract."""
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name, kind, mode, content in [
            ("d", tarfile.DIRTYPE, 0o750, ""),
            ("d/x.txt", tarfile.REGTYPE, 0o640, "x\n" * 100),
            ("d/link", tarfile.SYMTYPE, 0o755, "x.txt"),
            ("d/hard", tarfile.LNKTYPE, 0o640, "d/x.txt"),
            ("d/fifo", tarfile.FIFOTYPE, 0o600, ""),
            ("d/\u00e9/" + "long" * 50, tarfile.REGTYPE, 0o600, "e\n"),
            ("../up.txt", tarfile.REGTYPE, 0o644, "up\n"),
        ]:
            info = tarfile.TarInfo(name)
            info.type, info.mode, info.mtime = kind, mode, 1_700_000_000.5
            if kind == tarfile.REGTYPE:
                info.size = len(content)
            else:
                info.linkname = content
            archive.addfile(info, io.BytesIO(content.encode()))
    return data.getvalue()


ZIP, TAR = _zip(), _tar()


@unittest.skipIf(MACOS < 26, "the tools are from macOS 26.5")
class ParityTest(ToolTest):
    maxDiff = None

    def result(self, binary, argv, directory):
        """Everything a command did, in a fresh copy of the same files."""
        files = {
            "data.txt": b"b v1\na v2\n\tc\n",
            "data2.txt": b"b v1\na v3\n",
            "data.b64": b"aGkK\n",
            "letters.txt": "aAbB \u00e0\u00c9 sS\n".encode(),
            "data.txt.gz": gzip.compress(b"b v1\na v2\n", mtime=0),
            "tree/x.txt": b"v2\n",
            "tree/\u00e9.txt": b"v3\n" * 100,
            "tree/sub/y.txt": b"hi\n",
            "data.zip": ZIP,
            "data.tar": TAR,
        }
        for name, content in files.items():
            (directory / name).parent.mkdir(parents=True, exist_ok=True)
            (directory / name).write_bytes(content)
        for path in [*directory.rglob("*"), directory]:
            os.utime(path, (1_700_000_000, 1_700_000_000))
        inodes = [str(path.stat().st_ino) for path in directory.rglob("*")]
        result = self.run_tool(binary, *argv, input="Stdin line \u00e0 As\n", cwd=directory)
        after = {
            str(path.relative_to(directory)): (
                path.lstat().st_mode, path.read_bytes() if path.is_file() else None)
            for path in directory.rglob("*")
        }
        stdout, stderr = result.stdout, result.stderr
        for varying in [str(directory), *inodes]:
            stdout, stderr = stdout.replace(varying, "*"), stderr.replace(varying, "*")
        # rsync's messages have its process ID.
        stdout, stderr = (re.sub(r"\brsync\(\d+\)", "rsync(*)", s) for s in (stdout, stderr))
        return result.returncode, stdout, stderr, after

    def test_commands(self):
        commands = [c for c in COMMANDS if system_path(c.split(" ")[0])]
        for binary in self.each_binary():
            def run(numbered):
                index, command = numbered
                base = self.dir / binary.parent.name / str(index)
                argv = command.split(" ")
                return command, self.result(binary, argv, base / "ours"), self.result(None, argv, base / "real")

            with ThreadPoolExecutor(8) as pool:
                for command, ours, real in pool.map(run, enumerate(commands)):
                    with self.subTest(command=command):
                        self.assertEqual(ours, real)
