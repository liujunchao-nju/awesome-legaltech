import unittest

from tools.build_index import ROOT, build, catalogue


class DirectoryTest(unittest.TestCase):
    def test_merge_and_retain_topics(self):
        rows = catalogue("## A\n- [A](https://site.org/)\n## B\n- [B](https://site.org) - **[Open Source]**")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["topics"], ["A", "B"])
        self.assertTrue(rows[0]["opened"])
        self.assertFalse(rows[0]["capabilities"])

    def test_omit_untrusted_or_archived(self):
        self.assertEqual(catalogue("## A\n- [x](javascript:alert)\n- [y](https://user@site.org)\n"
                                   "## Deprecated / Archived\n- [x](https://site.org)"), [])

    def test_chinese_punctuation_and_nested_description_link(self):
        rows = catalogue("## Chinese LegalTech\n- [甲](https://site.org/)，查看[示例](https://demo.org/)。")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://site.org/")
        self.assertEqual(rows[0]["description"], "查看示例。")

    def test_real_data(self):
        rows = catalogue((ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertGreater(len(rows), 500)
        self.assertGreaterEqual(sum(bool(r["capabilities"]) for r in rows), 6)
        self.assertTrue(all(r["name"] for r in rows))
        self.assertTrue(any(r["chinese"] and "similar-case-review" in r["url"] for r in rows))

    def test_current_artifact(self):
        self.assertEqual(build(), (ROOT / "docs/index.html").read_text(encoding="utf-8"))
