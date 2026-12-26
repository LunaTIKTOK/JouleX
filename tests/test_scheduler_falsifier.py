"""Regression cases from the independent JouleX falsifier audit."""
from datetime import datetime, timedelta, timezone
import unittest

from joulex.orchestrator import (
    allocation_cost,
    run_simulation,
    schedule_greedy,
    schedule_orchestrator,
    sla_pct,
)


def prices(values):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [(start + timedelta(hours=i), value) for i, value in enumerate(values)]


def job(name, mw, start, end, hours=1):
    return dict(job_id=str(name), power_mw=mw, earliest_start=start,
                deadline=end, hours=hours)


class FixtureLog:
    """Trusted synthetic fixture, not an external or cryptographic verifier."""

    def __init__(self, verified):
        self.verified = verified
        self.records = []

    def append(self, **record):
        self.records.append(record)

    def messages(self):
        return self.records

    def verify_log(self):
        return {"ok": self.verified, "errors": [] if self.verified else ["synthetic"]}


class SchedulerFalsifierTests(unittest.TestCase):
    def test_completion_precedes_cost(self):
        p = prices([42, 25, 70, 87, 95, 6])
        jobs = [job(0, .3, 2, 6, 2), job(1, .6, 3, 6),
                job(2, .4, 1, 6, 4), job(3, .6, 3, 5, 2)]
        greedy = schedule_greedy(p, jobs)
        orch = schedule_orchestrator(p, jobs)
        self.assertEqual(sla_pct(jobs, greedy), 100)
        self.assertEqual(sla_pct(jobs, orch), 100)
        self.assertLessEqual(allocation_cost(p, jobs, orch), allocation_cost(p, jobs, greedy))

    def test_failed_audit_cannot_be_go(self):
        p = prices([79, 40, 24, 79, 27, 81])
        jobs = [job(0, .3, 2, 6, 2), job(1, .6, 3, 4),
                job(2, .4, 0, 1), job(3, .8, 4, 6)]
        for result in (False, 1, "true"):
            with self.subTest(verification=result):
                scored = run_simulation(p, jobs, source_label="SYNTHETIC", hcs=FixtureLog(result))
                self.assertEqual(scored["verdict"], "NO-GO")
                self.assertEqual(scored["auditable_pct"], 0)
        positive = run_simulation(p, jobs, source_label="SYNTHETIC", hcs=FixtureLog(True))
        self.assertEqual(positive["verdict"], "GO")
        self.assertEqual(positive["sla_pct"]["orchestrator"], 100)
        self.assertTrue(positive["comparison_eligible"])

    def test_bad_cost_rejected_without_audit(self):
        p, jobs = prices([50.0]), [job("a", 1., 0, 1)]
        for cost in (float("nan"), float("inf"), -100.0, True):
            with self.subTest(cost=cost):
                log = FixtureLog(True)
                with self.assertRaises(ValueError):
                    run_simulation(p, jobs, source_label="SYNTHETIC",
                                   coordination_cost_per_decision=cost, hcs=log)
                self.assertEqual(log.messages(), [])

    def test_invalid_inputs_rejected_without_audit(self):
        cases = [
            (prices([float("nan")]), [job("a", 1., 0, 1)], 1.0),
            (prices([50]), [job("a", float("inf"), 0, 1)], 1.0),
            (prices([50]), [job("a", .5, 0, 1), job("a", .5, 0, 1)], 1.0),
            (prices([50]), [job("a", 1., 0, 1, True)], 1.0),
            (prices([50]), [job("", 1., 0, 1)], 1.0),
            (prices([50]), [job("a", 1., 0, 0.5)], 1.0),
            (prices([50]), [job("a", 1., 0, 1)], float("nan")),
            (prices([50]), [job("a", 1., 0, 1)], -1.0),
        ]
        for p, jobs, capacity in cases:
            with self.subTest(prices=p, jobs=jobs, capacity=capacity):
                log = FixtureLog(True)
                with self.assertRaises(ValueError):
                    run_simulation(p, jobs, source_label="SYNTHETIC",
                                   capacity_mw=capacity, hcs=log)
                self.assertEqual(log.messages(), [])

    def test_incomplete_baseline_comparison_ineligible(self):
        p = prices([50, 1])
        jobs = [job("A", 1.0, 0, 2), job("B", 1.0, 1, 2)]
        scored = run_simulation(p, jobs, source_label="SYNTHETIC", hcs=FixtureLog(True))
        self.assertEqual(scored["sla_pct"]["greedy"], 50)
        self.assertEqual(scored["sla_pct"]["orchestrator"], 100)
        self.assertFalse(scored["comparison_eligible"])
        self.assertEqual(scored["verdict"], "NO-GO")

    def test_failed_coverage_even_when_log_claims_verified(self):
        class DroppedMessages(FixtureLog):
            def append(self, **record):
                pass

        p = prices([79, 40, 24, 79, 27, 81])
        jobs = [job(0, .3, 2, 6, 2), job(1, .6, 3, 4),
                job(2, .4, 0, 1), job(3, .8, 4, 6)]
        scored = run_simulation(p, jobs, source_label="SYNTHETIC", hcs=DroppedMessages(True))
        self.assertEqual(scored["verdict"], "NO-GO")
        self.assertEqual(scored["auditable_pct"], 0)


if __name__ == "__main__":
    unittest.main()
