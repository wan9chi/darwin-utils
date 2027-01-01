# darwin-utils

macOS's own command line tools, built from [Apple's open source releases](https://github.com/apple-oss-distributions) into one binary.

macOS doesn't allow `DYLD_INSERT_LIBRARIES` for the tools in `/bin`, `/usr/bin` and `/sbin`. It does for this binary, so a program that traces file access by injecting a library can run it in their place and get the same behavior.

## Usage

The binary runs the tool that `argv[0]` names. Run under its own name, it takes the tool from the first argument:

```sh
ln -s darwin-utils ls && ./ls -lO
./darwin-utils ls -lO
```

`darwin-utils --list` prints the names: the tools of macOS that uutils coreutils also has, plus `awk`, `find`, `sed`, `xargs`, `rsync`, `tar`, `zip`, `unzip`, the `grep` family, and `md5` and `sha1` to `sha512`. It needs macOS 11 or later and only links libraries that are part of it.

Three tools are missing. Apple's license for `arch`, the APSL, isn't permissive. The source of `timeout` isn't in the release the others are from. `uptime` needs a library that macOS 11 doesn't have.

`rsync` runs a second `rsync`, even to copy local files. As Apple's does, it takes that one from the `PATH`.

Unlike the system's, `tar` and `unzip` don't mark files as downloaded from the internet when they extract them from an archive that is.

## Building

With Xcode or its command line tools, for macOS 26 or later:

```sh
git submodule update --init
python3 scripts/build.py
python3 -m unittest discover -s tests
```

This makes `dist/<arch>/darwin-utils` for both architectures. The tests compare the tools with the system's, and need macOS 26 for that part.

## Sources

- `vendor/apple`: the commits Apple lists for one macOS release, which `vendor/apple/release.json` names.
- `vendor/libxo`: a library of Apple's tools. Version 1.6.0 prints what macOS does; `df` in 2.x prints `%%`.
- `vendor/xz`: only the headers of liblzma, which macOS has but its SDK doesn't.
- `patches`: `cp.patch`, `date.patch` and `split.patch` make options work on older versions of macOS. `mv.patch` runs `cp` and `rm` under their own names, so that this binary can stand in for them. The others replace private functions of macOS, which could change in any release, with public ones. A test checks that the binary only imports public ones.
- `compat`: stand-ins for private headers, and what the patches share.
- `scripts/tools.py`: which files and flags make up each tool.

To move to a newer macOS release, use its tag in [distribution-macOS](https://github.com/apple-oss-distributions/distribution-macOS/tags):

```sh
python3 scripts/apple_release.py update macos-265
```

## Releasing

Run the [Release workflow](https://github.com/wan9chi/darwin-utils/actions/workflows/release.yml) with a version such as `0.1.0`. It builds and tests `main`, creates the tag `v0.1.0`, and releases an archive for each architecture. The versions are our own, not those of macOS.

GitHub attests that the archives come from this workflow. To check one:

```sh
gh attestation verify darwin-utils-0.1.1-arm64.tar.gz --repo wan9chi/darwin-utils
```

## License

This repository's own code is under the [MIT license](LICENSE). The tools and libraries keep theirs, and the patches have the license of the file they change.

Everything in the binary has a permissive license. `scripts/build.py` checks each file it compiles, fails on any other license, and puts the notices in `THIRD_PARTY_NOTICES.txt` next to the binary. `unzip` has our own `compat/unzip_match.c` because part of the original isn't allowed to be sold.
