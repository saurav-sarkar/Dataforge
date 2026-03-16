#!/usr/bin/env python3
"""
DFMiner — Load Testing Script
Simulates concurrent users hitting the DFMiner API to establish performance baselines.

Usage:
    python tests/load_test.py                       # 10 users, 5 iterations
    python tests/load_test.py --users 25 --iters 10 # 25 concurrent users
    python tests/load_test.py --base-url http://myhost:8001 --token <jwt>

Requires: httpx (pip install httpx)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from dataclasses import dataclass, field

import httpx

# ─── Config ──────────────────────────────────────────────────────────────────

DEFAULT_BASE_URL = "http://localhost:8001/api/dfminer"
DEFAULT_USERS = 10
DEFAULT_ITERATIONS = 5
TIMEOUT = 30.0


@dataclass
class RequestResult:
    endpoint: str
    method: str
    status: int
    duration_ms: float
    error: str | None = None


@dataclass
class LoadTestReport:
    total_requests: int = 0
    successful: int = 0
    failed: int = 0
    errors: dict[str, int] = field(default_factory=dict)
    results_by_endpoint: dict[str, list[float]] = field(default_factory=dict)

    def add(self, result: RequestResult):
        self.total_requests += 1
        if result.status < 400:
            self.successful += 1
        else:
            self.failed += 1
            key = f"{result.endpoint}:{result.status}"
            self.errors[key] = self.errors.get(key, 0) + 1

        if result.endpoint not in self.results_by_endpoint:
            self.results_by_endpoint[result.endpoint] = []
        self.results_by_endpoint[result.endpoint].append(result.duration_ms)


# ─── Test Scenarios ──────────────────────────────────────────────────────────

async def test_health(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/health")
        return RequestResult("GET /health", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /health", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_health_detailed(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/health/detailed")
        return RequestResult("GET /health/detailed", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /health/detailed", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_connections_list(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/connections")
        return RequestResult("GET /connections", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /connections", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_history_list(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/history", params={"limit": 10})
        return RequestResult("GET /history", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /history", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_saved_queries_list(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/saved-queries")
        return RequestResult("GET /saved-queries", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /saved-queries", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_audit_list(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/audit", params={"limit": 10})
        return RequestResult("GET /audit", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /audit", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_projects_list(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/projects")
        return RequestResult("GET /projects", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /projects", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_admin_analytics(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/admin/analytics")
        return RequestResult("GET /admin/analytics", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /admin/analytics", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_generate_sql(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.post(f"{base}/ai/generate-sql", json={
            "prompt": "Show all active employees",
            "connection_id": "test-conn",
        })
        return RequestResult("POST /ai/generate-sql", "POST", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("POST /ai/generate-sql", "POST", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_feedback_stats(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/ai/feedback-stats")
        return RequestResult("GET /ai/feedback-stats", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai/feedback-stats", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_training_stats(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/ai/training/stats")
        return RequestResult("GET /ai/training/stats", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai/training/stats", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_embedding_stats(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/ai/embeddings/stats")
        return RequestResult("GET /ai/embeddings/stats", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai/embeddings/stats", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


# All test scenarios
SCENARIOS = [
    test_health,
    test_health_detailed,
    test_connections_list,
    test_history_list,
    test_saved_queries_list,
    test_audit_list,
    test_projects_list,
    test_admin_analytics,
    test_ai_generate_sql,
    test_ai_feedback_stats,
    test_ai_training_stats,
    test_ai_embedding_stats,
]


# ─── Runner ──────────────────────────────────────────────────────────────────

async def run_user(
    user_id: int,
    base_url: str,
    token: str,
    iterations: int,
    report: LoadTestReport,
    semaphore: asyncio.Semaphore,
):
    """Simulate a single user executing all test scenarios."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    async with semaphore:
        async with httpx.AsyncClient(
            timeout=TIMEOUT,
            headers=headers,
            follow_redirects=True,
        ) as client:
            for _i in range(iterations):
                for scenario in SCENARIOS:
                    result = await scenario(client, base_url)
                    report.add(result)


async def run_load_test(
    base_url: str,
    token: str,
    num_users: int,
    iterations: int,
):
    """Run the full load test with concurrent users."""
    report = LoadTestReport()
    semaphore = asyncio.Semaphore(num_users)  # Control concurrency

    print(f"\n{'='*70}")
    print(f"  DFMiner Load Test")
    print(f"  Base URL   : {base_url}")
    print(f"  Users      : {num_users}")
    print(f"  Iterations : {iterations}")
    print(f"  Scenarios  : {len(SCENARIOS)}")
    print(f"  Total Reqs : {num_users * iterations * len(SCENARIOS)}")
    print(f"{'='*70}\n")

    start = time.perf_counter()

    tasks = [
        run_user(uid, base_url, token, iterations, report, semaphore)
        for uid in range(num_users)
    ]
    await asyncio.gather(*tasks)

    total_time = time.perf_counter() - start

    # ─── Print Report ────────────────────────────────────────────────────
    print(f"\n{'='*70}")
    print(f"  RESULTS")
    print(f"{'='*70}")
    print(f"  Total Time     : {total_time:.1f}s")
    print(f"  Total Requests : {report.total_requests}")
    print(f"  Successful     : {report.successful}")
    print(f"  Failed         : {report.failed}")
    print(f"  Throughput     : {report.total_requests / total_time:.1f} req/s")
    print()

    # Per-endpoint stats
    print(f"  {'Endpoint':<30} {'Count':>6} {'Avg':>8} {'P50':>8} {'P95':>8} {'P99':>8} {'Max':>8}")
    print(f"  {'-'*28}  {'-'*6} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")

    for endpoint in sorted(report.results_by_endpoint.keys()):
        durations = sorted(report.results_by_endpoint[endpoint])
        count = len(durations)
        avg = statistics.mean(durations)
        p50 = durations[int(count * 0.50)]
        p95 = durations[int(min(count * 0.95, count - 1))]
        p99 = durations[int(min(count * 0.99, count - 1))]
        mx = durations[-1]
        print(f"  {endpoint:<30} {count:>6} {avg:>7.1f}ms {p50:>7.1f}ms {p95:>7.1f}ms {p99:>7.1f}ms {mx:>7.1f}ms")

    if report.errors:
        print(f"\n  Errors:")
        for key, cnt in sorted(report.errors.items()):
            print(f"    {key}: {cnt}")

    print(f"\n{'='*70}\n")

    # Return summary for CI usage
    return {
        "total_time_s": round(total_time, 2),
        "total_requests": report.total_requests,
        "successful": report.successful,
        "failed": report.failed,
        "throughput_rps": round(report.total_requests / total_time, 1),
        "endpoints": {
            ep: {
                "avg_ms": round(statistics.mean(d), 1),
                "p95_ms": round(sorted(d)[int(min(len(d) * 0.95, len(d) - 1))], 1),
            }
            for ep, d in report.results_by_endpoint.items()
        },
    }


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="DFMiner Load Test")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API base URL")
    parser.add_argument("--token", default="", help="JWT auth token")
    parser.add_argument("--users", type=int, default=DEFAULT_USERS, help="Concurrent users")
    parser.add_argument("--iters", type=int, default=DEFAULT_ITERATIONS, help="Iterations per user")
    parser.add_argument("--json-output", help="Write JSON summary to file")
    args = parser.parse_args()

    summary = asyncio.run(run_load_test(
        base_url=args.base_url,
        token=args.token,
        num_users=args.users,
        iterations=args.iters,
    ))

    if args.json_output:
        with open(args.json_output, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"  JSON summary written to {args.json_output}")

    # Exit non-zero if error rate > 10%
    if summary["failed"] > summary["total_requests"] * 0.1:
        print("  FAIL: Error rate exceeded 10%")
        sys.exit(1)


if __name__ == "__main__":
    main()
