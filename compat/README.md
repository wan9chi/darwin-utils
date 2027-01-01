# compat

Our own code that the tools include:

- Stand-ins for private Apple headers that the public SDK lacks. Most of Apple's versions are under the APSL, so these are written from the few names the tools use, not copied. They don't declare anything from macOS that isn't public.
- `usbuf.h`, for a library that macOS 11 lacks.
- `resolve_beneath.h` and `mknodat.h`, which `scripts/tools.py` includes in tools that use a flag or functions older versions of macOS lack.
- `unzip_match.c`, in place of unzip's `match.c`. Part of that one has an older license that doesn't allow selling it.
- `primary_weight.h` and `getopt_optional.h`, which patches use in place of a private function and one that macOS 11 lacks part of.
