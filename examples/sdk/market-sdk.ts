// Minimal CodeTrials Public Launch Surface SDK example.

import { MarketClient } from "../../sdk/typescript/src/market.js";

const client = new MarketClient({ baseUrl: "http://127.0.0.1:8765" });

await client.generateMarketPositioning();
await client.generateLandingPage();
await client.generateDemoRequestSchema();
await client.initMarketPipeline();
const lead = await client.addMarketLead("appsec", "discovery", "warm_intro");
const leadPayload = lead.lead as { lead_id: string };
await client.moveMarketLead(leadPayload.lead_id, "demo");

console.log(await client.getMarketReadiness());
