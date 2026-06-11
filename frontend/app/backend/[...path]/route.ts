import { NextRequest, NextResponse } from "next/server";

const BACKEND_API_URL = (
  process.env.BACKEND_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");
const API_SHARED_SECRET = process.env.API_SHARED_SECRET || "";
const MAX_BODY_BYTES = 256 * 1024;
const WINDOW_MS = 60_000;
const MAX_REQUESTS_PER_WINDOW = 30;
const MAX_MUTATIONS_PER_WINDOW = 10;

type Bucket = { count: number; resetAt: number };

const globalBuckets = globalThis as typeof globalThis & {
  fraudOpsRateBuckets?: Map<string, Bucket>;
};
const rateBuckets =
  globalBuckets.fraudOpsRateBuckets ||
  (globalBuckets.fraudOpsRateBuckets = new Map<string, Bucket>());

const ALLOWED_ROUTES = [
  { method: "GET", pattern: /^\/api\/health$/ },
  { method: "GET", pattern: /^\/api\/alerts$/ },
  { method: "GET", pattern: /^\/api\/alerts\/A-\d+\/context$/ },
  { method: "POST", pattern: /^\/api\/alerts\/A-\d+\/investigate$/ },
  { method: "GET", pattern: /^\/api\/cases\/CASE-\d+\/draft$/ },
  { method: "GET", pattern: /^\/api\/cases\/CASE-\d+$/ },
  { method: "POST", pattern: /^\/api\/cases\/CASE-\d+\/decision$/ },
];

function clientAddress(request: NextRequest): string {
  return (
    request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ||
    request.headers.get("x-real-ip") ||
    "unknown"
  );
}

function rateLimited(request: NextRequest, path: string): boolean {
  const now = Date.now();
  const key = `${clientAddress(request)}:${request.method}:${path}`;
  const bucket = rateBuckets.get(key);
  if (!bucket || now >= bucket.resetAt) {
    rateBuckets.set(key, { count: 1, resetAt: now + WINDOW_MS });
    return false;
  }
  bucket.count += 1;
  const maximum =
    request.method === "POST"
      ? MAX_MUTATIONS_PER_WINDOW
      : MAX_REQUESTS_PER_WINDOW;
  return bucket.count > maximum;
}

async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  const { path: segments } = await context.params;
  const path = `/${segments.join("/")}`;
  const allowed = ALLOWED_ROUTES.some(
    (route) => route.method === request.method && route.pattern.test(path),
  );
  if (!allowed) {
    return NextResponse.json({ detail: "Not found" }, { status: 404 });
  }
  if (rateLimited(request, path)) {
    return NextResponse.json(
      { detail: "Demo rate limit exceeded. Try again shortly." },
      { status: 429 },
    );
  }

  const contentLength = Number(request.headers.get("content-length") || "0");
  if (contentLength > MAX_BODY_BYTES) {
    return NextResponse.json(
      { detail: "Request body too large" },
      { status: 413 },
    );
  }

  const body =
    request.method === "GET" || request.method === "HEAD"
      ? undefined
      : await request.arrayBuffer();
  if (body && body.byteLength > MAX_BODY_BYTES) {
    return NextResponse.json(
      { detail: "Request body too large" },
      { status: 413 },
    );
  }

  const headers = new Headers();
  headers.set("Accept", "application/json");
  if (body) headers.set("Content-Type", "application/json");
  if (API_SHARED_SECRET) {
    headers.set("X-FraudOps-Proxy-Token", API_SHARED_SECRET);
  }
  headers.set("X-Forwarded-For", clientAddress(request));

  try {
    const response = await fetch(`${BACKEND_API_URL}${path}`, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
    });
    return new NextResponse(response.body, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "FraudOps API is unavailable" },
      { status: 502 },
    );
  }
}

export const dynamic = "force-dynamic";
export const GET = proxy;
export const POST = proxy;
