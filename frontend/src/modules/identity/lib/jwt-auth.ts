import { jwtVerify } from "jose";

import { JWT_TYPE_AUTH } from "@/constants/jwt";
import { MS_PER_SECOND } from "@/constants/time";

import type { AccessTokenPayload } from "../types";

/** Base64 encodes data in 4-character groups; padding restores that width. */
const BASE64_GROUP_SIZE = 4;

function resolveJwtSecret(): Uint8Array | null {
  const raw = process.env.AUTH_JWT_SECRET ?? process.env.SECRET_KEY;
  if (!raw || raw.trim().length === 0) {
    return null;
  }
  return new TextEncoder().encode(raw);
}

function padBase64Url(segment: string): string {
  const padded = segment.replace(/-/g, "+").replace(/_/g, "/");
  const remainder = padded.length % BASE64_GROUP_SIZE;
  if (remainder === 0) {
    return padded;
  }
  return padded + "=".repeat(BASE64_GROUP_SIZE - remainder);
}

/** Fallback when JWT secret is not configured in the frontend runtime. */
export function decodeJwtPayloadUnsafe(
  token: string,
): AccessTokenPayload | null {
  try {
    const segment = token.split(".")[1];
    if (!segment) {
      return null;
    }
    const json = atob(padBase64Url(segment));
    const payload = JSON.parse(json) as AccessTokenPayload;
    if (
      typeof payload.exp !== "number" ||
      payload.exp * MS_PER_SECOND <= Date.now()
    ) {
      return null;
    }
    if (payload.type !== JWT_TYPE_AUTH || typeof payload.role !== "string") {
      return null;
    }
    return payload;
  } catch {
    return null;
  }
}

/** Whether the claim names a company or is absent, as for the owner's users. */
function isCompanyClaim(claim: unknown): claim is string | undefined {
  return claim === undefined || typeof claim === "string";
}

/** Verify access_token the same way the backend does (signature + expiry). */
export async function verifyAccessToken(
  token: string,
): Promise<AccessTokenPayload | null> {
  const secret = resolveJwtSecret();
  if (!secret) {
    return decodeJwtPayloadUnsafe(token);
  }

  try {
    const { payload } = await jwtVerify(token, secret);
    if (payload.type !== JWT_TYPE_AUTH) {
      return null;
    }
    const role = payload.role;
    if (typeof role !== "string") {
      return null;
    }
    const company = payload.company;
    if (!isCompanyClaim(company)) {
      return null;
    }
    return {
      sub: payload.sub ?? "",
      email: typeof payload.email === "string" ? payload.email : "",
      role,
      type: payload.type,
      company,
      exp: payload.exp ?? 0,
      iat: payload.iat ?? 0,
    };
  } catch {
    return null;
  }
}
