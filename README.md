# darwin-utils

macOS's own command line tools, such as `ls`, `cp`, `grep`, `sed`, `find` and `tar`, built from [Apple's open source releases](https://github.com/apple-oss-distributions) into one binary.

## Why

[Vite Task](https://github.com/voidzero-dev/vite-task), the task runner behind `vp run` in [Vite+](https://viteplus.dev), caches tasks by tracking the files they read and write. On macOS, it does this by using `DYLD_INSERT_LIBRARIES` to inject a library into every program a task runs, and macOS doesn't allow that for the programs it ships.

So Vite Task runs darwin-utils in place of the system's tools. It can be tracked, and because it's built from Apple's sources, commands behave as they do outside `vp run`.

The shells, `sh` and `bash`, come from [oils-for-unix-build](https://github.com/wan9chi/oils-for-unix-build).

If you use Vite Task, you don't need to install this: it's built in. It can also be useful to other programs that inject libraries this way.

## Usage

Download the archive for your architecture, `arm64` or `x86_64`, from [Releases](https://github.com/wan9chi/darwin-utils/releases). The binary needs macOS 11 or later, and nothing else.

Pass it the name of a tool, or run it through a link with that name:

```sh
./darwin-utils ls -lO
ln -s darwin-utils ls && ./ls -lO
```

To list the tools it has:

```sh
./darwin-utils --list
```

To check that an archive was built by this repository's workflow:

```sh
gh attestation verify darwin-utils-0.3.0-arm64.tar.gz --repo wan9chi/darwin-utils
```

## Development

Building needs macOS 26 or later, with Xcode or its command line tools:

```sh
git submodule update --init
python3 scripts/build.py
python3 -m unittest discover -s tests
```

This makes `dist/<arch>/darwin-utils` for both architectures, and compares the tools with the system's.

To move to the sources of a newer macOS release, use its tag in [distribution-macOS](https://github.com/apple-oss-distributions/distribution-macOS/tags):

```sh
python3 scripts/apple_release.py update macos-265
```

To release, run the [Release workflow](https://github.com/wan9chi/darwin-utils/actions/workflows/release.yml) with a version such as `0.1.0`. The versions are our own, not those of macOS.

## License

This repository's own code is under the [MIT license](LICENSE). The tools and libraries keep theirs, and the patches have the license of the file they change.

Everything in the binary has a permissive license. The notices are in `THIRD_PARTY_NOTICES.txt`, next to the binary in each archive.
