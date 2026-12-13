"""Run in this directory using Python 3.10+."""
import sys
import unittest
if sys.argv[1:] == ["--answer"]:
    import answer as solution
elif sys.argv[1:]:
    raise SystemExit("Usage: python check.py [--answer]")
else:
    import work as solution


import sqlite3


class Interrupted(Exception):
    pass


class Payments(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE received(id TEXT PRIMARY KEY);
            CREATE TABLE balance(total INTEGER NOT NULL);
            INSERT INTO balance VALUES(0);
        """)

    def deliver(self, event_id, cents, crash=None):
        def fault(phase):
            if phase == crash:
                raise Interrupted(phase)
        return solution.consume(self.db, event_id, cents, fault)

    def state(self):
        self.assertFalse(self.db.in_transaction)
        return self.db.execute("""
            SELECT total, (SELECT count(*) FROM received) FROM balance
        """).fetchone()

    def test_lost_ack(self):
        with self.assertRaises(Interrupted):
            self.deliver("p17", 2300, "before_ack")
        self.assertEqual(self.state(), (2300, 1))
        self.assertEqual(self.deliver("p17", 2300), "duplicate")
        self.assertEqual(self.deliver("p18", 900), "applied")
        self.assertEqual(self.state(), (3200, 2))

    def test_interrupted_before_commit(self):
        with self.assertRaises(Interrupted):
            self.deliver("p17", 2300, "before_commit")
        self.assertEqual(self.state(), (0, 0))
        self.assertEqual(self.deliver("p17", 2300), "applied")
        self.assertEqual(self.state(), (2300, 1))

    def test_same_amount_different_id(self):
        self.deliver("a", 900)
        self.deliver("b", 900)
        self.assertEqual(self.state(), (1800, 2))

    def test_many_retries(self):
        self.assertEqual(self.deliver("x", 25), "applied")
        for _ in range(12):
            self.assertEqual(self.deliver("x", 25), "duplicate")
        self.assertEqual(self.state(), (25, 1))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
