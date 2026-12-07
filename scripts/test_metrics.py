import unittest

from metrics import analyze, summarize, markdown


def ev(t, event, label=None):
    return {"created_at": "2026-12-07T10:%02d:00Z" % t, "event": event, "label": {"name": label} if label else None}


def comment(body):
    return {"body": body}


ISSUE = {"number": 9, "title": "Thing", "state": "closed", "created_at": "2026-12-07T10:00:00Z"}
SPEC = comment("<!-- factory:spec -->\n## Spec\n\n**Target:** projects/AdamAddon\n")
RUN = comment("<!-- factory:status -->\n**Building.**\n<!-- run: abc123 -->")
MERGED = [{"state": "closed", "merged_at": "2026-12-07T10:30:00Z"}]
EVENTS = [ev(1, "labeled", "Refining"), ev(2, "labeled", "Ready for approval"),
          ev(5, "labeled", "Approved"), ev(6, "labeled", "Building"), ev(16, "unlabeled", "Building"),
          ev(16, "labeled", "Your QA")]


class MetricsTest(unittest.TestCase):
    def test_no_spec_is_not_a_task(self):
        self.assertIsNone(analyze(ISSUE, EVENTS, [comment("just text")], []))

    def test_first_run_task(self):
        t = analyze(ISSUE, EVENTS, [SPEC, RUN], MERGED)
        self.assertEqual((t["target"], t["mode"], t["result"]), ("projects/AdamAddon", "B", "merged"))
        self.assertEqual((t["runs"], t["questions"], t["stuck"], t["adam_comments"]), (1, 0, 0, 0))
        self.assertTrue(t["first_run"])
        self.assertEqual((t["refine_min"], t["approve_min"], t["build_min"], t["review_min"], t["total_min"]),
                         (1.0, 3.0, 10.0, 14.0, 30.0))

    def test_question_and_retry(self):
        events = EVENTS + [ev(20, "labeled", "Building"), ev(25, "unlabeled", "Building"), ev(25, "labeled", "Your QA")]
        comments = [SPEC, RUN, comment("<!-- factory:question -->\nWhich colour?"), comment("Blue."), RUN]
        t = analyze(ISSUE, events, comments, MERGED)
        self.assertEqual((t["runs"], t["questions"], t["adam_comments"]), (2, 1, 1))
        self.assertFalse(t["first_run"])
        self.assertEqual((t["build_min"], t["review_min"]), (15.0, 5.0))  # both runs; last QA

    def test_basic_a_and_open_pr(self):
        t = analyze(dict(ISSUE, state="open"), EVENTS, [SPEC], [{"state": "open", "merged_at": None}])
        self.assertEqual((t["mode"], t["result"], t["total_min"]), ("A", "PR open", None))

    def test_ready_set_before_refining_is_ignored(self):
        events = [ev(0, "labeled", "Ready for approval")] + EVENTS
        self.assertEqual(analyze(ISSUE, events, [SPEC], MERGED)["refine_min"], 1.0)

    def test_summary_and_markdown(self):
        tasks = [analyze(ISSUE, EVENTS, [SPEC, RUN], MERGED),
                 analyze(dict(ISSUE, number=10, state="open"), EVENTS, [SPEC], [])]
        s = summarize(tasks)
        self.assertEqual((s["tasks"], s["merged"], s["first_run"], s["basic_b"]), (2, 1, 1, 1))
        self.assertEqual(s["median_build_min"], 10.0)
        text = markdown(tasks, s)
        self.assertIn("| #9 | Thing |", text)
        self.assertIn("Done on the first run: 1 (100% of merged)", text)


if __name__ == "__main__":
    unittest.main()
