// Cloudflare Pages and the local preview both read the generated out/_headers.
const revalidate = "public, max-age=0, must-revalidate";
const immutable = "public, max-age=31536000, immutable";

// Content-addressed directories. A URL below them never changes its bytes.
const versioned = ["/_atlas/", "/_next/static/"];

export const securityHeaders = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  // "Mein Standort" is the only device capability the atlas asks for.
  "Permissions-Policy": "geolocation=(self), camera=(), microphone=(), payment=()",
};

// Later rules never repeat a header of an earlier one for the same path:
// Cloudflare joins repeated values with a comma instead of replacing them.
export const rules = [
  { paths: ["/*"], headers: securityHeaders },
  {
    paths: ["/", "/index.html", "/404.html", "/atlas-release.json"],
    headers: { "Cache-Control": revalidate },
  },
  {
    // Crawlers and legacy clients ask for these by name. A day keeps repeat
    // visits from revalidating them without pinning a change for long.
    paths: ["/favicon.ico", "/robots.txt", "/sitemap.xml"],
    headers: { "Cache-Control": "public, max-age=86400" },
  },
  { paths: versioned.map((prefix) => `${prefix}*`), headers: { "Cache-Control": immutable } },
];

const escape = (text) => text.replace(/[.+^${}()|[\]\\]/g, "\\$&");

export function headersFile() {
  const lines = [];
  for (const { paths, headers } of rules) {
    for (const path of paths) {
      lines.push(path, ...Object.entries(headers).map(([name, value]) => `  ${name}: ${value}`));
    }
  }
  return `${lines.join("\n")}\n`;
}

// Read a _headers file the way Cloudflare documents it: every matching rule
// applies in file order, a repeated header joins with a comma and "! Name"
// drops what earlier rules added.
export function parseHeadersFile(text) {
  const parsed = [];
  for (const line of text.split("\n")) {
    if (!line.trim() || line.trim().startsWith("#")) continue;
    if (!/^\s/.test(line)) {
      const path = line.trim();
      if ((path.match(/\*/g) ?? []).length > 1) throw Error(`More than one splat: ${path}`);
      const pattern = new RegExp(`^${path.split("*").map(escape).join(".*")}$`);
      parsed.push({ path, pattern, headers: [] });
      continue;
    }
    const rule = parsed.at(-1);
    if (!rule) throw Error(`Header without a path: ${line}`);
    const detach = /^\s+!\s*(\S+)\s*$/.exec(line);
    const [, name, value] = detach ? [] : (/^\s+([^:\s]+):\s*(.*)$/.exec(line) ?? []);
    if (detach) rule.headers.push({ name: detach[1], detach: true });
    else if (name) rule.headers.push({ name, value });
    else throw Error(`Invalid header line: ${line}`);
  }
  if (parsed.length > 100) throw Error("Cloudflare reads at most 100 header rules");
  if (text.split("\n").some((line) => line.length > 2000))
    throw Error("Cloudflare reads at most 2,000 characters per line");
  return parsed;
}

export function matchHeaders(parsed, path) {
  /** @type {Record<string, string>} */
  const headers = {};
  for (const rule of parsed) {
    if (!rule.pattern.test(path)) continue;
    for (const { name, value, detach } of rule.headers) {
      const key = name.toLowerCase();
      if (detach) delete headers[key];
      else headers[key] = key in headers ? `${headers[key]}, ${value}` : value;
    }
  }
  return headers;
}

export const beaconUrl = "https://static.cloudflareinsights.com/beacon.min.js";

// Only the production map needs the two Cloudflare Web Analytics endpoints.
// Leaflet and React position elements through style attributes.
export function contentSecurityPolicy(scriptHashes, analytics = false) {
  const directives = {
    "default-src": ["'self'"],
    "script-src": [
      "'self'",
      ...scriptHashes.map((hash) => `'sha256-${hash}'`),
      ...(analytics ? [beaconUrl] : []),
    ],
    "style-src": ["'self'", "'unsafe-inline'"],
    "img-src": ["'self'", "data:", "blob:"],
    "font-src": ["'self'"],
    "connect-src": ["'self'", ...(analytics ? ["https://cloudflareinsights.com/cdn-cgi/rum"] : [])],
    "manifest-src": ["'self'"],
    "worker-src": ["'self'"],
    "object-src": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
  };
  return Object.entries(directives)
    .map(([name, sources]) => `${name} ${sources.join(" ")}`)
    .join("; ");
}
