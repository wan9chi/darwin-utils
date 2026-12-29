# compat

Our own code that the tools include:

- Stand-ins for private Apple headers that the public SDK lacks. Most of Apple's versions are under the APSL, so these are written from the few names the tools use, not copied. They don't declare anything from macOS that isn't public.
- `resolve_beneath.h`, which `scripts/tools.py` includes in tools that pass a flag older versions of macOS reject.
- `primary_weight.h` and `getopt_optional.h`, which patches use in place of a private function and one that macOS 11 lacks part of.
