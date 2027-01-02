import io
import json
import unittest

from count import comments, summarize


def row(uid=1, date=1, text="own changed"):
    return {
        "user": {"id": uid, "type": "User", "login": f"example{uid}"},
        "created_at": f"2027-01-{date:02}T10:12:13Z",
        "body": "trial-v1 " + text + "\r\nextra line",
    }


class Pilot(unittest.TestCase):
    def test_grouping(self):
        self.assertEqual(summarize([row(), row(), row(2, 1, "example changed")]), [2, 0, 1, 1, 0])
        self.assertEqual(summarize([row(1, 2), row(), row(2, 2, "own blocked")]), [1, 1, 1, 1, 1])

    def test_block_is_not_completion_or_return(self):
        self.assertEqual(
            summarize([row(text="example blocked"), row(1, 2, "own unsure")]), [1, 0, 1, 0, 0]
        )

    def test_exclusions(self):
        bad = [
            row(text="own changed trailing"),
            row(text="example"),
            {},
            dict(row(), author_association="CONTRIBUTOR"),
            dict(row(), body="quoted\ntrial-v1 own changed"),
        ]
        for login, kind in [("AryanSaini26", "User"), ("example", "Bot")]:
            bad.append(dict(row(), user={"id": 1, "type": kind, "login": login}))
        self.assertEqual(summarize(bad), [0] * 5)

    def test_pagination(self):
        pages = iter([[row()] * 100, [row(1, 2)]])

        def read(*args, **kwargs):
            return io.BytesIO(json.dumps(next(pages)).encode())

        self.assertEqual(summarize(comments("MyFinance", 76, read)), [1, 1, 1, 1, 0])

    def test_partial_data_fails(self):
        with self.assertRaises(RuntimeError):
            list(
                comments(
                    "MyFinance", 76, lambda *a, **kw: io.BytesIO(json.dumps([{}] * 100).encode())
                )
            )
