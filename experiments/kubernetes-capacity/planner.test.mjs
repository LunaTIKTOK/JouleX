import test from "node:test";
import assert from "node:assert/strict";
import { plan } from "./planner.mjs";
const now=1_800_000_000_000;
const image="example.invalid/inference@sha256:"+"0".repeat(64);
const base={cluster:"a",region:"ca",model:"model@revision",image,gpuResource:"nvidia.com/gpu",
 slots:1,tokensPerSecond:100,p95FirstTokenMs:100,microsPerMillionTokens:1_000_000,expiresAt:now+60_000};
const job={id:"one",region:"ca",model:base.model,image,tokens:1000,minTokensPerSecond:50,
 maxP95FirstTokenMs:500,budgetMicros:2_000,deadline:now+60_000};
const scenario=(offers=[base],jobs=[job])=>({now,offers,jobs});
test("equivalent chips matched by measured service envelope",()=>{
 const b={...base,cluster:"b",gpuResource:"amd.com/gpu",microsPerMillionTokens:500_000};
 const r=plan(scenario([base,b]));
 assert.equal(r.assigned[0].cluster,"b");
 assert.equal(r.assigned[0].estimatedCostMicros,500);
 assert.equal(r.assigned[0].manifest.spec.suspend,true);
 assert.equal(r.assigned[0].manifest.spec.template.spec.containers[0].resources.limits["amd.com/gpu"],"1");
});
test("snapshot planning cannot oversubscribe a pool",()=>{
 const r=plan(scenario([base],[job,{...job,id:"two"}]));
 assert.equal(r.assigned.length,1);assert.deepEqual(r.unmatched,["two"]);
 assert.equal(base.slots,1);
});
test("substitutes another cluster if cheapest lacks available slot",()=>{
 const r=plan(scenario([base,{...base,cluster:"b",microsPerMillionTokens:1_500_000}],[job,{...job,id:"two"}]));
 assert.deepEqual(r.assigned.map(x=>x.cluster),["a","b"]);
});
for (const [name,patch] of Object.entries({region:{region:"us"},model:{model:"other"},
  artifact:{image:"example.invalid/inference@sha256:"+"1".repeat(64)},speed:{tokensPerSecond:49},
  latency:{p95FirstTokenMs:501},expiry:{expiresAt:now+10_000},price:{microsPerMillionTokens:3_000_000}})){
 test(name+" mismatch stays unmatched",()=>assert.deepEqual(plan(scenario([{...base,...patch}])).unmatched,["one"]));
}
test("deadline must cover predicted duration",()=>assert.deepEqual(plan(scenario([base],[{...job,deadline:now+1000}])).unmatched,["one"]));
test("duplicate cluster offer rejected",()=>assert.throws(()=>plan(scenario([base,base])),/duplicate/));
test("duplicate request rejected",()=>assert.throws(()=>plan(scenario([base],[job,job])),/duplicate/));
test("integer input and pinned image required",()=>{
 assert.throws(()=>plan(scenario([{...base,slots:1.1}])),/invalid/);
 assert.throws(()=>plan(scenario([base],[{...job,image:"inference:latest"}])),/invalid/);
});
test("submicro fee rounds upward",()=>assert.equal(plan(scenario([{...base,microsPerMillionTokens:1}])).assigned[0].estimatedCostMicros,1));
