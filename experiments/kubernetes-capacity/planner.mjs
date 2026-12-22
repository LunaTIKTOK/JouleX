import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const integer = (x, min, max = Number.MAX_SAFE_INTEGER) =>
  Number.isSafeInteger(x) && x >= min && x <= max;
const text = x => typeof x === "string" && x.length > 0 && x.length <= 256;
const pinnedImage = x => text(x) && /@sha256:[0-9a-f]{64}$/.test(x);
const resourceName = x => text(x) && /^(?:[a-z0-9.-]+)\/[a-zA-Z0-9_.-]+$/.test(x);
const time = x => integer(x, 1);
const ceilDiv = (n, d) => n / d + (n % d === 0n ? 0n : 1n);

// One synthetic snapshot, one inventory pool per cluster. Not a distributed lease service.
export function plan({ now, offers, jobs }) {
  if (!time(now) || !Array.isArray(offers) || !Array.isArray(jobs))
    throw new Error("invalid scenario");
  const seen = new Set();
  const inventory = offers.map(o => {
    if (!text(o.cluster) || seen.has(o.cluster) || !text(o.region) ||
        !text(o.model) || !pinnedImage(o.image) || !resourceName(o.gpuResource) ||
        !integer(o.slots, 1) || !integer(o.tokensPerSecond, 1) ||
        !integer(o.p95FirstTokenMs, 1) || !integer(o.microsPerMillionTokens, 1, 1e9) ||
        !time(o.expiresAt)) throw new Error("invalid or duplicate offer");
    seen.add(o.cluster);
    return { ...o };
  }).sort((a,b) => a.microsPerMillionTokens-b.microsPerMillionTokens ||
    (a.cluster < b.cluster ? -1 : a.cluster > b.cluster ? 1 : 0));
  seen.clear();
  const requests = jobs.map(j => {
    if (!text(j.id) || seen.has(j.id) || !text(j.region) || !text(j.model) ||
        !pinnedImage(j.image) || !integer(j.tokens, 1, 1e9) ||
        !integer(j.minTokensPerSecond, 1) || !integer(j.maxP95FirstTokenMs, 1) ||
        !integer(j.budgetMicros, 0) || !time(j.deadline) || j.deadline <= now)
      throw new Error("invalid or duplicate request");
    seen.add(j.id);
    return { ...j };
  }).sort((a,b) => a.deadline-b.deadline || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const assigned = [], unmatched = [];
  for (const j of requests) {
    let choice;
    for (const o of inventory) {
      if (!o.slots || o.region !== j.region || o.model !== j.model || o.image !== j.image ||
        o.tokensPerSecond < j.minTokensPerSecond || o.p95FirstTokenMs > j.maxP95FirstTokenMs)
        continue;
      const cost = ceilDiv(BigInt(j.tokens)*BigInt(o.microsPerMillionTokens), 1_000_000n);
      const seconds = ceilDiv(BigInt(j.tokens),BigInt(o.tokensPerSecond)) +
        ceilDiv(BigInt(o.p95FirstTokenMs),1000n);
      if (cost > BigInt(j.budgetMicros) || seconds > 86400n) continue;
      const finish = BigInt(now)+seconds*1000n;
      if (finish > BigInt(j.deadline) || finish > BigInt(o.expiresAt)) continue;
      o.slots--;
      choice = { jobId:j.id, cluster:o.cluster, estimatedCostMicros:Number(cost), 
        estimatedSeconds:Number(seconds), offerExpiresAt:o.expiresAt,
        manifest: {
          apiVersion:"batch/v1", kind:"Job",
          metadata:{ generateName:"joulex-draft-" },
          spec:{ suspend:true, backoffLimit:0, activeDeadlineSeconds:Number(seconds),
            template:{ spec:{ restartPolicy:"Never", automountServiceAccountToken:false,
              containers:[{ name:"inference", image:j.image,
                resources:{ limits:{ [o.gpuResource]:"1" } } }]
            }}
          }
        }
      };
      break;
    }
    if (choice) assigned.push(choice); else unmatched.push(j.id);
  }
  return { assigned, unmatched };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { console.log(JSON.stringify(plan(JSON.parse(readFileSync(0,"utf8"))),null,2)); }
  catch (e) { console.error(e.message); process.exitCode = 1; }
}
