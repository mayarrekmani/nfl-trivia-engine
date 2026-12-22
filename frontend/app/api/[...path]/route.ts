// Signed-in requests come here, so the sign-in cookie belongs to this website (Safari blocks
// third-party cookies). Everything else still goes straight to the API.
import type { NextRequest } from "next/server";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
// every header the API reads; anything else stays with this website
const PASS_ON = ["content-type", "cookie", "x-csrf-token", "x-requested-with", "idempotency-key", "x-player"];

async function forward(req: NextRequest) {
  const headers = new Headers();
  for (const name of PASS_ON) {
    const v = req.headers.get(name);
    if (v) headers.set(name, v);
  }
  // With the shared secret the API can limit requests per visitor rather than per website server.
  const secret = process.env.PROXY_SECRET;
  if (secret) {
    headers.set("x-proxy-secret", secret);
    headers.set("x-visitor-ip", req.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "");
  }
  let res: Response;
  try {
    res = await fetch(API + req.nextUrl.pathname.slice("/api".length) + req.nextUrl.search, {
      method: req.method, headers, redirect: "manual", cache: "no-store",
      body: req.method === "GET" ? undefined : await req.arrayBuffer(),
    });
  } catch {
    return Response.json({ detail: "Could not reach the game server. Retry." }, { status: 502 });
  }
  const out = new Headers();
  for (const name of ["content-type", "retry-after"]) {
    const v = res.headers.get(name);
    if (v) out.set(name, v);
  }
  for (const cookie of res.headers.getSetCookie()) out.append("set-cookie", cookie);
  return new Response(res.status === 204 ? null : res.body, { status: res.status, headers: out });
}

export { forward as GET, forward as POST };
