#!/usr/bin/env python3
"""Builds dist/<arch>-apple-darwin/darwin-utils for each architecture.

Each tool is a program with its own main() and global names that clash with
other tools'. So each is linked into one object file (`ld -r`) that exports only
its main(), renamed, and those objects are linked with src/main.c.
"""

import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import licenses
from tools import APPLE, LIBMD_DIGESTS, LIBUTIL_SOURCES, LIBXO_SOURCES, NAMES, ROOT, TOOLS, VENDOR

BUILD = ROOT / "build"
DIST = ROOT / "dist"
MACOS_MIN = "11.0"
# The names Rust uses in target triples, and the ones clang does.
ARCHS = {"aarch64": "arm64", "x86_64": "x86_64"}
LIBRARIES = ["-lncurses", "-lz", "-lbz2", "-llzma", "-lc++"]

COMPILE_FLAGS = [
    "-Os",
    "-D__FBSDID=__RCSID",
    f"-ffile-prefix-map={ROOT}=.",
    # The sources aren't ours to keep free of warnings, but calling a function
    # that MACOS_MIN lacks would crash there.
    "-Wno-everything",
    "-Werror=unguarded-availability",
    "-Werror=unguarded-availability-new",
    "-Werror=implicit-function-declaration",
]
INCLUDES = [
    ROOT / "compat",
    VENDOR / "libxo" / "libxo",
    BUILD / "include",
    APPLE / "libmd" / "include",
    VENDOR / "xz" / "src" / "liblzma" / "api",
]


def run(*args, **kwargs):
    result = subprocess.run([str(a) for a in args], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, **kwargs)
    if result.returncode != 0:
        raise SystemExit(f"$ {' '.join(map(str, args))}\n{result.stdout}")
    return result.stdout


class Build:
    def __init__(self, arch):
        self.dir = BUILD / arch
        self.dir.mkdir(parents=True, exist_ok=True)
        self.target = ["-arch", ARCHS[arch], f"-mmacosx-version-min={MACOS_MIN}"]
        self.output = DIST / f"{arch}-apple-darwin" / "darwin-utils"
        self.inputs = set()
        self.generated = set()

    def compile(self, source, output, flags=()):
        """Compiles one file, and records the files of ours it includes."""
        output.parent.mkdir(parents=True, exist_ok=True)
        deps = output.with_suffix(".d")
        cplusplus = source.suffix == ".cc"
        run("clang++" if cplusplus else "clang", "-c", *self.target, *COMPILE_FLAGS,
            "-std=c++20" if cplusplus else "-std=gnu11", *flags,
            *(f"-I{i}" for i in INCLUDES), "-MMD", "-MF", deps, source, "-o", output)
        listed = deps.read_text().replace("\\\n", " ").split(":", 1)[1]
        self.inputs.update(Path(p).resolve() for p in listed.split())
        return output

    def combine(self, objects, output, main=None):
        """Links objects into one, hiding everything but the renamed main()."""
        hide = []
        if main:
            hide = [f"-Wl,-alias,_main,_{main}", f"-Wl,-exported_symbol,_{main}"]
        run("clang", "-r", "-nostdlib", *self.target, *hide, *objects, "-o", output)
        return output

    def tool(self, name):
        tool = TOOLS[name]
        source_dir = patched_dir(tool) if tool.patch else tool.dir
        out = self.dir / name
        objects = []
        for source in tool.sources:
            path = source_dir / source
            if path.suffix == ".y":
                out.mkdir(parents=True, exist_ok=True)
                generated = out / f"{path.stem}.c"
                run("yacc", "-d", "-o", generated, path)
                self.inputs.add(path)
                self.generated.add(generated)
                path = generated
            objects.append(self.compile(path, out / f"{path.stem}.o",
                                        [*tool.flags, f"-I{source_dir}", f"-I{out}"]))
        return self.combine(objects, self.dir / f"{name}.o", main=main_name(name))

    def libraries(self):
        objects = [self.compile(VENDOR / "libxo" / "libxo" / s, self.dir / "libxo" / f"{s[:-2]}.o")
                   for s in LIBXO_SOURCES]
        objects += [self.compile(APPLE / "libutil" / s, self.dir / "libutil" / f"{s[:-2]}.o")
                    for s in LIBUTIL_SOURCES]
        # What libmd's generate_sources.sh does.
        template_path = APPLE / "libmd" / "libmd" / "mdXhl.c"
        template = template_path.read_text()
        self.inputs.add(template_path)
        for digest, length in LIBMD_DIGESTS.items():
            prefix = digest.upper() + ("" if digest == "md5" else "_")
            header = "sha.h" if digest == "sha1" else f"{digest}.h"
            text = (template.replace("mdX.h", header).replace("mdX", digest)
                    .replace("MDX_CTX", f"{digest.upper()}_CTX").replace("MDX", prefix))
            path = self.dir / "libmd" / f"{digest}hl.c"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"#define LENGTH {length}\n{text}")
            objects.append(self.compile(path, path.with_suffix(".o")))
        return self.combine(objects, self.dir / "libraries.o")

    def link(self, jobs):
        with ThreadPoolExecutor(jobs) as pool:
            tools = [pool.submit(self.tool, name) for name in TOOLS]
            libraries = pool.submit(self.libraries)
            objects = [t.result() for t in tools] + [libraries.result()]
        main = self.compile(ROOT / "src" / "main.c", self.dir / "main.o", [f"-I{BUILD}"])
        self.output.parent.mkdir(parents=True, exist_ok=True)
        run("clang", *self.target, "-Wl,-dead_strip", "-Wl,-x", main, *objects, *LIBRARIES,
            "-o", self.output)
        # Ad-hoc, and without the hardened runtime: that would refuse injected
        # libraries.
        run("codesign", "--force", "--sign", "-", "--identifier", "darwin-utils", self.output)

    def check_licenses(self):
        ours = [p for p in self.inputs if VENDOR in p.parents or "patched" in p.parts]
        # yacc copies its own code into what it generates.
        problems = [f"{licenses.key(p)}: {why}" for p in sorted([*ours, *self.generated])
                    for why in [licenses.problem(p)] if why]
        if problems:
            raise SystemExit("not permissively licensed:\n  " + "\n  ".join(problems))
        (self.output.parent / "THIRD_PARTY_NOTICES.txt").write_text(licenses.notices(ours))
        shutil.copy(ROOT / "LICENSE", self.output.parent)


def main_name(name):
    return f"tool_{name}_main"


def patched_dir(tool):
    """Where patch_sources() put a patched copy of the tool's directory."""
    return BUILD / "patched" / tool.dir.relative_to(ROOT)


def patch_sources():
    shutil.rmtree(BUILD / "patched", ignore_errors=True)
    for tool in TOOLS.values():
        if tool.patch:
            copy = patched_dir(tool)
            shutil.copytree(tool.dir, copy)
            run("patch", "-p1", "--forward", "--fuzz=0", "-d", copy.parent,
                "-i", ROOT / "patches" / tool.patch)


def write_generated():
    # Just these headers, without the rest of their directories. Links, so the
    # license check sees the real files.
    for name, target in {
        "libxo/xo.h": VENDOR / "libxo" / "libxo" / "xo.h",
        "libutil.h": APPLE / "libutil" / "libutil.h",
    }.items():
        link = BUILD / "include" / name
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.is_symlink():
            link.symlink_to(target)
    owners = {n: tool for tool, t in TOOLS.items() for n in t.names}
    lines = [f"extern tool_main {main_name(t)};" for t in TOOLS]
    lines += ["static const struct tool tools[] = {"]
    lines += [f'\t{{"{n}", {main_name(owners[n])}}},' for n in NAMES]
    lines += ["};", ""]
    (BUILD / "tools.inc").write_text("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=ARCHS, action="append", help="default: both")
    parser.add_argument("--jobs", type=int, default=os.cpu_count())
    args = parser.parse_args()
    if not (APPLE / "text_cmds" / "cat").exists():
        sys.exit("the sources are missing; run: git submodule update --init")
    if "SDKROOT" not in os.environ:
        sdk = subprocess.run(["xcrun", "--sdk", "macosx", "--show-sdk-path"], check=True,
                             stdout=subprocess.PIPE, text=True)
        os.environ["SDKROOT"] = sdk.stdout.strip()
    patch_sources()
    write_generated()
    for arch in args.arch or ARCHS:
        build = Build(arch)
        build.link(args.jobs)
        build.check_licenses()
        print(f"{build.output.relative_to(ROOT)}  {build.output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
