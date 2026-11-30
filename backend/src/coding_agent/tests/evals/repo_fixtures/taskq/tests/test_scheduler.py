import unittest

from backend.src.coding_agent.tests.evals.fixtures.repo.taskq.taskq import Scheduler


class SchedulerTest(unittest.TestCase):
    def test_priority_order(self):
        s = Scheduler()
        s.add("low", priority=1)
        s.add("high", priority=5)
        self.assertEqual(s.next_ready(), "high")

    def test_ties_go_to_first_added(self):
        s = Scheduler()
        s.add("a", priority=1)
        s.add("b", priority=1)
        self.assertEqual(s.next_ready(), "a")

    def test_dependencies_block_until_completed(self):
        s = Scheduler()
        s.add("build", priority=1)
        s.add("test", priority=9, depends_on=["build"])
        self.assertEqual(s.next_ready(), "build")
        s.complete("build")
        self.assertEqual(s.next_ready(), "test")
        s.complete("test")
        self.assertIsNone(s.next_ready())

    def test_add_validates(self):
        s = Scheduler()
        s.add("a")
        with self.assertRaises(ValueError):
            s.add("a")
        with self.assertRaises(ValueError):
            s.add("b", depends_on=["missing"])

    def test_complete_unknown_raises(self):
        with self.assertRaises(KeyError):
            Scheduler().complete("missing")


if __name__ == "__main__":
    unittest.main()
