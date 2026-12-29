#!/usr/bin/env python3
"""Keeps vendor/apple at the commits Apple lists for one macOS release.

  apple_release.py check         fail if a submodule isn't at its commit
  apple_release.py update TAG    move to a release, such as macos-265 for macOS 26.5

Apple tags each release in its distribution-macOS repository, which has the
commit of every project as a submodule.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

APPLE = Path(__file__).resolve().parent.parent / "vendor" / "apple"
DISTRIBUTION = "https://github.com/apple-oss-distributions/distribution-macOS"
RELEASE_FILE = APPLE / "release.json"


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE, text=True
    ).stdout.strip()


def fetch_release(tag, projects):
    """The tag and commit of each project in a macOS release."""
    with tempfile.TemporaryDirectory() as tmp:
        git("clone", "-q", "--bare", "--depth=1", "-c", "advice.detachedHead=false",
            f"--branch={tag}", DISTRIBUTION, tmp)
        manifest = json.loads(git("show", "HEAD:release.json", cwd=tmp))
        tags = {entry["project"]: entry["tag"] for entry in manifest["projects"]}
        commits = {p: git("rev-parse", f"HEAD:{p}", cwd=tmp) for p in projects}
    return {
        "tag": tag,
        "release": manifest["release"],
        "projects": {p: {"tag": tags[p], "commit": commits[p]} for p in projects},
    }


def main():
    current = json.loads(RELEASE_FILE.read_text())
    if sys.argv[1:] == ["check"]:
        published = fetch_release(current["tag"], list(current["projects"]))
        if published != current:
            sys.exit(f"{RELEASE_FILE.name} differs from {current['tag']} in distribution-macOS")
        for project, entry in current["projects"].items():
            head = git("rev-parse", "HEAD", cwd=APPLE / project)
            if head != entry["commit"]:
                sys.exit(f"vendor/apple/{project} is at {head}, not {entry['commit']}")
        print(f"vendor/apple is at {current['release']}")
    elif len(sys.argv) == 3 and sys.argv[1] == "update":
        release = fetch_release(sys.argv[2], list(current["projects"]))
        for project, entry in release["projects"].items():
            git("fetch", "-q", "--depth=1", "origin", entry["commit"], cwd=APPLE / project)
            git("checkout", "-q", entry["commit"], cwd=APPLE / project)
        RELEASE_FILE.write_text(json.dumps(release, indent=2) + "\n")
        print(f"moved vendor/apple to {release['release']}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
