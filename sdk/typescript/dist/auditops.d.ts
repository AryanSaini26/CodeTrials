export interface AuditOpsOptions {
    baseUrl: string;
    token?: string;
}
export declare class AuditOpsClient {
    private readonly baseUrl;
    private readonly token?;
    constructor(options: AuditOpsOptions);
    private headers;
    private get;
    summary(): Promise<Record<string, unknown>>;
    area(name: string): Promise<Record<string, unknown>>;
    commercialOffers(): Promise<Record<string, unknown>[]>;
    frontendRoutes(): Promise<Record<string, unknown>[]>;
}
