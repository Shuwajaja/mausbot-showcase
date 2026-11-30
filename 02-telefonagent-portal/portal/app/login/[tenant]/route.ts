// Demo sign-in: sets the session tenant cookie (no password, synthetic users only).
import { NextResponse } from "next/server";

export async function GET(_req: Request, ctx: { params: Promise<{ tenant: string }> }) {
  const { tenant } = await ctx.params;
  if (!/^demo-[a-z]+$/.test(tenant)) return new NextResponse("bad tenant", { status: 400 });
  // relative Location keeps the same host the browser used, so the cookie is sent back
  const res = new NextResponse(null, { status: 303, headers: { Location: `/portal/${tenant}` } });
  res.cookies.set("demo_tenant", tenant, { httpOnly: true, sameSite: "lax", path: "/" });
  return res;
}
