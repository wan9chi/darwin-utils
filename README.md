# darwin-utils

macOS's command line tools (`ls`, `cp`, `grep`, `sed`, `find`, `tar` and so on) in one binary, built from [Apple's open source releases](https://github.com/apple-oss-distributions).

## Why

We made this for [Vite Task](https://github.com/voidzero-dev/vite-task), the task runner behind `vp run` in [Vite+](https://viteplus.dev).

To cache a task, Vite Task needs to know which files it reads and writes. On macOS, it finds out by injecting a library into the task's processes with `DYLD_INSERT_LIBRARIES`. But this doesn't work for programs that come with macOS, such as `/bin/ls` and `/usr/bin/grep`, so Vite Task can't see which files they use.

So when a task runs one of these tools, Vite Task swaps in the one from this binary on the fly. If you use Vite Task, you don't have to do anything: keep writing `ls`, `grep` or `/bin/ls` in your tasks as usual. The tools are built from Apple's source code, so they work like the ones on your Mac.

`sh` and `bash` are not included. Vite Task gets those from [oils-for-unix-build](https://github.com/wan9chi/oils-for-unix-build).

## Usage

Vite Task already includes this binary. To use it on its own, download it from [Releases](https://github.com/wan9chi/darwin-utils/releases). It runs on macOS 11 and later.

Put the tool's name first:

```sh
./darwin-utils ls -lO
```

Or make a link named after the tool:

```sh
ln -s darwin-utils ls
./ls -lO
```

List all the tools:

```sh
./darwin-utils --list
```

## Development

You need macOS 26 or later, and Xcode or its command line tools.

```sh
git submodule update --init
python3 scripts/build.py
python3 -m unittest discover -s tests
```

The binaries are in `dist/<arch>/darwin-utils`. The tests compare them with the tools on your Mac.

To update Apple's sources, pick a tag from [distribution-macOS](https://github.com/apple-oss-distributions/distribution-macOS/tags):

```sh
python3 scripts/apple_release.py update macos-265
```

To publish a release, run the [Release workflow](https://github.com/wan9chi/darwin-utils/actions/workflows/release.yml) with a new version number, such as `0.1.0`. It doesn't need to match a macOS version.

## License

Our own code is under the [MIT license](LICENSE). Apple's tools and the other libraries keep their own licenses. A patch has the same license as the file it changes.

Everything that goes into the binary has a permissive license. Each download includes the full notices in `THIRD_PARTY_NOTICES.txt`.
