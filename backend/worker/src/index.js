const JSON_HEADERS = { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" };

function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), { status, headers: { ...JSON_HEADERS, ...extra } });
}

function allowedOrigin(request, env) {
  const origin = request.headers.get("Origin");
  const allowlist = (env.ALLOWED_ORIGINS || "").split(",").map(x => x.trim()).filter(Boolean);
  return origin && allowlist.includes(origin) ? origin : null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = allowedOrigin(request, env);
    const cors = origin ? {
      "access-control-allow-origin": origin,
      "access-control-allow-methods": "GET, POST, PATCH, OPTIONS",
      "access-control-allow-headers": "Authorization, Content-Type, Idempotency-Key",
      "vary": "Origin"
    } : {};

    if (request.method === "OPTIONS") {
      if (!origin) return json({ error: "origin_not_allowed" }, 403);
      return new Response(null, { status: 204, headers: { ...cors, "access-control-max-age": "600" } });
    }

    if (url.pathname === "/health" && request.method === "GET") {
      return json({ service: "winwin-api", status: "scaffold-only", requests_enabled: false }, 200, cors);
    }

    // Intentionally fail closed. No request or personal data is accepted until
    // authentication, authorization, encryption, rate limits and D1 are configured.
    if (url.pathname.startsWith("/v1/")) {
      return json({
        error: "service_not_configured",
        message: "درخواست خرید تا زمان راه‌اندازی احراز هویت و پایگاه داده فعال نیست."
      }, 503, cors);
    }

    return json({ error: "not_found" }, 404, cors);
  }
};
