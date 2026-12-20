"""Offline synthetic regression for unequal-power scheduling swaps."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from joulex.orchestrator import _improve, allocation_cost, schedule_orchestrator


def prices(values):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [(start + timedelta(hours=i), value) for i, value in enumerate(values)]


def job(name, mw, start, end, hours=1):
    return dict(job_id=name, power_mw=mw, earliest_start=start, deadline=end, hours=hours)


class SchedulerCapacity(unittest.TestCase):
    def test_rejects_swap_that_overloads_cheaper_hour(self):
        jobs = [job("A", .7, 0, 2), job("B", .3, 0, 2), job("C", .6, 0, 1)]
        start = {"A": [1], "B": [0], "C": [0]}
        self.assertEqual(_improve(prices([10, 40]), jobs, start, 1.0), start)

    def test_keeps_feasible_unequal_swap(self):
        jobs = [job("A", .7, 0, 2), job("B", .4, 0, 2), job("C", .25, 0, 1)]
        start = {"A": [1], "B": [0], "C": [0]}
        price = prices([10, 40])
        improved = _improve(price, jobs, start, 1.0)
        self.assertEqual(improved, {"A": [0], "B": [1], "C": [0]})
        self.assertLess(allocation_cost(price, jobs, improved), allocation_cost(price, jobs, start))

    def test_capacity_independently_recomputed_for_seeded_jobs(self):
        rng = Random(20261220)
        for case in range(200):
            jobs = []
            for i in range(8):
                start = rng.randrange(0, 8)
                end = rng.randrange(start + 1, 13)
                jobs.append(job(str(i), rng.randrange(2, 9) / 10, start, end,
                                rng.randrange(1, end - start + 1)))
            alloc = schedule_orchestrator(prices([rng.randrange(90) for _ in range(12)]), jobs, 1.0)
            for h in range(12):
                load = sum(j["power_mw"] for j in jobs if h in alloc[j["job_id"]])
                self.assertLessEqual(load, 1.0 + 1e-9, (case, h))


if __name__ == "__main__":
    unittest.main()
