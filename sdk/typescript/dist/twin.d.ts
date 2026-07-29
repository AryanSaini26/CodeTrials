import type { TwinGoldenVector } from "./twin-vectors.js";
export { verifyTwinGoldenVector } from "./twin-vectors.js";
export declare const TWIN_API_AREAS: readonly ["models", "snapshots", "participants", "transitions", "properties", "assumptions", "abstractions", "verification-runs", "simulations", "counterexamples", "suggestions", "envelopes", "gates", "traces", "conformance", "calibration", "readiness"];
export type TwinArea = (typeof TWIN_API_AREAS)[number];
export declare class TwinClient {
    private readonly baseUrl;
    private readonly token?;
    constructor(baseUrl?: string, token?: string | undefined);
    areas(): readonly TwinArea[];
    readiness(): Promise<Record<string, unknown>>;
    area(name: TwinArea): Promise<Record<string, unknown>>;
    verify(area: TwinArea, payload: Record<string, unknown>): Promise<Record<string, unknown>>;
    pilotAppliance(): Promise<Record<string, unknown>>;
    commercialOffer(): Promise<Record<string, unknown>>;
    private get;
    private request;
}
export type { TwinGoldenVector };
