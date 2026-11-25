"""Small reproducible retrieval smoke benchmark, not a production-scale quality study."""

import argparse
import json
import math
import statistics
import time
from pathlib import Path

from sbms.client import client as make_client
from sbms.packages import pack_directory

parser = argparse.ArgumentParser()
parser.add_argument("--seed", action="store_true")
parser.add_argument("--namespace", default="demo")
parser.add_argument("--output", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
queries = json.loads((root / "benchmarks/queries.json").read_text())
report = {"corpus": "8 bundled illustrative skills", "queries": len(queries), "results": {}}
with make_client() as client:
    if args.seed:
        for directory in sorted((root / "examples/skills").iterdir()):
            response = client.post(
                "/api/v1/skills/import",
                files={"file": ("skill.zip", pack_directory(directory), "application/zip")},
                data={"namespace": args.namespace, "source": "bundled-example", "tags": "demo"},
            )
            if response.status_code != 409:
                response.raise_for_status()
    # Warm the model before timing retrieval; model download and cold-start time are excluded.
    response = client.post("/api/v1/search", json={"query": "PDF", "namespace": args.namespace})
    response.raise_for_status()
    for mode in ("keyword", "semantic", "hybrid"):
        recalls, ndcgs, latencies, details = [], [], [], []
        for item in queries:
            start = time.perf_counter()
            response = client.post(
                "/api/v1/search",
                json={
                    "query": item["query"],
                    "mode": mode,
                    "namespace": args.namespace,
                    "limit": 5,
                },
            )
            response.raise_for_status()
            latencies.append((time.perf_counter() - start) * 1000)
            names = [result["name"] for result in response.json()["results"]]
            relevant = set(item["relevant"])
            recalls.append(len(set(names) & relevant) / len(relevant))
            dcg = sum(
                1 / math.log2(rank + 2) for rank, name in enumerate(names) if name in relevant
            )
            ideal = sum(1 / math.log2(rank + 2) for rank in range(min(5, len(relevant))))
            ndcgs.append(dcg / ideal)
            details.append(
                {"query": item["query"], "returned": names, "relevant": item["relevant"]}
            )
        report["results"][mode] = {
            "recall_at_5": statistics.mean(recalls),
            "ndcg_at_5": statistics.mean(ndcgs),
            "median_ms": statistics.median(latencies),
            "p95_ms": sorted(latencies)[math.ceil(0.95 * len(latencies)) - 1],
            "details": details,
        }
rendered = json.dumps(report, ensure_ascii=False, indent=2)
if args.output:
    args.output.write_text(rendered + "\n")
print(rendered)
