// Machine-readable rights reservations (owner decision 2026-11-05). Not legal advice: these are the owner's chosen signals.
// Compliant crawlers honour them; they do not block anyone (docs/RIGHTS-AND-CITATION.md, "What enforcement exists").
//   /.well-known/tdmrep.json   W3C TDM Reservation Protocol (https://www.w3.org/community/reports/tdmrep/)
//   tdm-reservation / tdm-policy / X-Robots-Tag response headers on every response (Cloudflare Worker and portable server alike)
// The policy page is atlas/data-licence.html. The origin comes from the request, so no hostname is hard-coded.
export const TDM_PATH = '/.well-known/tdmrep.json';
export const POLICY_PATH = '/data-licence.html';
export const RIGHTS_HEADERS = { 'X-Robots-Tag': 'noai, noimageai', 'tdm-reservation': '1' };

export function tdmrep(origin) {
  return [
    { location: '/*', 'tdm-reservation': 1, 'tdm-policy': new URL(POLICY_PATH, origin).href },
  ];
}

// Add the reservation headers to a response (a copy, so immutable fetch responses work too).
export function withRights(response, request) {
  const headers = new Headers(response.headers);
  for (const [k, v] of Object.entries(RIGHTS_HEADERS)) headers.set(k, v);
  headers.set('tdm-policy', new URL(POLICY_PATH, request.url).href);
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

export function tdmrepResponse(request) {
  const headers = {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'public, max-age=3600',
    'X-Content-Type-Options': 'nosniff',
  };
  if (!['GET', 'HEAD'].includes(request.method))
    return new Response(null, { status: 405, headers: { ...headers, Allow: 'GET, HEAD' } });
  const body = JSON.stringify(tdmrep(new URL(request.url).origin), null, 2) + '\n';
  return new Response(request.method === 'HEAD' ? null : body, { headers });
}
