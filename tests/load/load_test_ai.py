#!/usr/bin/env python3
"""
DASM AI — Load Testing Script (Week 23 — Task 23.3)

Simulates concurrent users hitting DASM AI endpoints to establish performance baselines.

Usage:
    python tests/load/load_test_ai.py                       # 10 users, 5 iterations
    python tests/load/load_test_ai.py --users 25 --iters 10
    python tests/load/load_test_ai.py --base-url http://localhost:8000/api/v1 --token <jwt>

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

DEFAULT_BASE_URL = "http://localhost:8000/api/v1"
DEFAULT_USERS = 10
DEFAULT_ITERATIONS = 5
TIMEOUT = 30.0

# Placeholder IDs for testing (will 404 if not present — still measures latency)
TEST_MAPPING_ID = "00000000-0000-0000-0000-000000000001"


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


async def test_ai_list_suggestions(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/mappings/{TEST_MAPPING_ID}/ai-suggestions")
        return RequestResult("GET /ai-suggestions", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai-suggestions", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_quality_score(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/mappings/{TEST_MAPPING_ID}/quality-score")
        return RequestResult("GET /quality-score", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /quality-score", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_generate_transform(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.post(f"{base}/mappings/{TEST_MAPPING_ID}/ai-generate-transform", json={
            "target_field_name": "EMPLOYEE_NUMBER",
            "source_field_name": "emp_no",
        })
        return RequestResult("POST /ai-generate-transform", "POST", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("POST /ai-generate-transform", "POST", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_ai_resolve_reference(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.post(f"{base}/mappings/{TEST_MAPPING_ID}/ai-resolve-reference", json={
            "target_field_name": "BUSINESS_UNIT",
        })
        return RequestResult("POST /ai-resolve-reference", "POST", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("POST /ai-resolve-reference", "POST", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_unified_dashboard(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/ai-dashboard/unified", params={"days": 30})
        return RequestResult("GET /ai-dashboard/unified", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai-dashboard/unified", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_dfminer_metrics(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/ai-dashboard/dfminer-metrics", params={"days": 30})
        return RequestResult("GET /ai-dashboard/dfminer-metrics", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /ai-dashboard/dfminer-metrics", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_cross_system_bridge_status(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/cross-system/bridge-status")
        return RequestResult("GET /cross-system/bridge-status", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /cross-system/bridge-status", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


async def test_cross_system_dfminer_refs(client: httpx.AsyncClient, base: str) -> RequestResult:
    start = time.perf_counter()
    try:
        resp = await client.get(f"{base}/cross-system/dfminer-ref-tables")
        return RequestResult("GET /cross-system/dfminer-ref-tables", "GET", resp.status_code,
                             (time.perf_counter() - start) * 1000)
    except Exception as e:
        return RequestResult("GET /cross-system/dfminer-ref-tables", "GET", 0,
                             (time.perf_counter() - start) * 1000, str(e))


# All test scenarios
SCENARIOS = [
    test_ai_list_suggestions,
    test_ai_quality_score,
    test_ai_generate_transform,
    test_ai_resolve_reference,
    test_unified_dashboard,
    test_dfminer_metrics,
    test_cross_system_bridge_status,
    test_cross_system_dfminer_refs,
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
    semaphore = asyncio.Semaphore(num_users)

    print(f"\n{'='*70}")
    print(f"  DASM AI Load Test")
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
    print(f"  {'Endpoint':<35} {'Count':>6} {'Avg':>8} {'P50':>8} {'P95':>8} {'P99':>8} {'Max':>8}")
    print(f"  {'-'*33}  {'-'*6} {'-'*8} {'-'*8} {'-'*8} {'-'*8} {'-'*8}")

    for endpoint in sorted(report.results_by_endpoint.keys()):
        durations = sorted(report.results_by_endpoint[endpoint])
        count = len(durations)
        avg = statistics.mean(durations)
        p50 = durations[int(count * 0.50)]
        p95 = durations[int(min(count * 0.95, count - 1))]
        p99 = durations[int(min(count * 0.99, count - 1))]
        mx = durations[-1]
        print(f"  {endpoint:<35} {count:>6} {avg:>7.1f}ms {p50:>7.1f}ms {p95:>7.1f}ms {p99:>7.1f}ms {mx:>7.1f}ms")

    if report.errors:
        print(f"\n  Errors:")
        for key, cnt in sorted(report.errors.items()):
            print(f"    {key}: {cnt}")

    print(f"\n{'='*70}\n")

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
    parser = argparse.ArgumentParser(description="DASM AI Load Test")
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
