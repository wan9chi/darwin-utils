"""What the license check of the build accepts."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import licenses  # noqa: E402

BSD = "/* Copyright... Redistribution and use in source and binary forms, with or without... */\n"
GPL = "/* under the terms of the GNU General Public License */\n"
BISON = "/* As a special exception, ... the Bison parser skeleton ... License ... */\n"
NOT_SOLD = """/*
 * Permission is granted to redistribute this software so long as it is not
 * sold for profit.
 */
"""


class LicensesTest(unittest.TestCase):
    def problem(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "file.c")
            path.write_text(text)
            with mock.patch.object(licenses, "key", str):
                return licenses.problem(path)

    def test_accepts(self):
        # Not a comment.
        string = 'f("/*", "GNU General Public License", "*/");\n'
        for text in [BSD, BISON + GPL, BSD + string]:
            self.assertIsNone(self.problem(text), text)

    def test_refuses(self):
        for text, why in {
            "int x;\n": "no known license",
            GPL: "GPL",
            NOT_SOLD: "no commercial use",
            # Bison's exception is only about the GPL.
            BISON + GPL + "/* Apple Public Source License */\n": "APSL",
            # Not only at the top.
            BSD + "int x;\n" * 10000 + GPL: "GPL",
        }.items():
            self.assertEqual(self.problem(text), why)


if __name__ == "__main__":
    unittest.main()
