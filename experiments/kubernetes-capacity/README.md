# JouleX · Kubernetes capacity pilot

**Trade the service envelope, not the chip.** This offline planner matches synthetic inference requests to available cluster slots using exact model/revision label, image digest, region, total output-token budget, minimum throughput, maximum p95 time to first token, deadline, and offer expiry.

```sh
node --test planner.test.mjs
node planner.mjs < example.json
```

The invented example matches two requests across two clusters (with different chip resources), then leaves one unmatched because inventory is exhausted. All money is integer hypothetical microdollars. No network request, Kubernetes connection, reservation across processes, payments, customer data or real workload occurs. The generated Kubernetes Batch Job manifests are **suspended drafts** using a deliberately nonexistent image; they are neither runnable workload definitions nor validated against a live Kubernetes API. Never apply these examples to a cluster.

## Architecture

* Supplier adapters would publish authenticated, measured availability by cluster, model revision, engine version, hardware, context length class, concurrency, power headroom and expiry.
* A deterministic admission service would use transactional, short-lived reservations, unique job IDs, and confirmed release; this isolated planner only prevents overselling within one snapshot.
* A Kubernetes adapter would translate accepted reservations to compatible workloads and use per-cluster resource quotas, least-privilege RBAC and real image validation. Kubernetes/Kueue owns actual admission; a quote is not a reservation or an execution result.
* An independent verifier would record metered tokens, latency, completion and acceptance before settlement, with reconciliation for uncertain writes and no double payment.

Compatible GPU resources are not interchangeable for tensor-parallel partitions spanning slow links. Route independent jobs between centres; let cluster-local schedulers handle tightly coupled work. Supplier claims here are unverified fixtures, not observed benchmarks. No assertion that the same image actually runs on different architectures.

## Next acceptance gate

In two disposable Kubernetes clusters, supply a real pinned open model and adapter image; benchmark both offers under matched context and load; prove no duplicate reservations across concurrent buyers, stale offers rejected, cluster failures reconciled, model and data isolation enforced, and deadline/cost receipts independently verified. Then compare completed useful work and cost against a single-cluster scheduler. No production dispatch or money until that separate gate passes.

References: [Kueue MultiKueue](https://kueue.sigs.k8s.io/docs/concepts/multikueue/), [Kubernetes Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/), [vLLM distributed serving](https://docs.vllm.ai/en/latest/serving/parallelism_scaling/).

This is a narrow experimental addition, not a replacement for JouleX's existing paper exchange.
