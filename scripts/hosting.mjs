// One description of how a static host serves the export. vercel.json holds
// the routes generated here (a test keeps both in step), the export writes
// the same rules as out/_headers for Cloudflare and Netlify, and the Cloudflare
// fallback for missing assets reads the versioned prefixes. Keep this module
// free of Node imports: the fallback Worker bundles it.

const revalidate = "public, max-age=0, must-revalidate";
const immutable = "public, max-age=31536000, immutable";

// Content-addressed directories. A URL below them never changes its bytes.
export const versioned = ["/_atlas/", "/_next/static/"];
// A stale tab can ask for a hash that the current release no longer has. A
// rollback may publish it again, so that answer must never be stored.
export const missing = { status: 404, headers: { "Cache-Control": "no-store" } };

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

// "/a/*" and "/b/*" become "/(?:a|b)/.*"; exact files become "/(?:x|y)", with
// a trailing "?" when the list also names the root document.
function vercelSource(paths) {
  if (paths.length === 1 && paths[0] === "/*") return "/.*";
  const splat = paths.every((path) => path.endsWith("/*"));
  if (!splat && paths.some((path) => path.includes("*")))
    throw Error(`Mixed exact and prefix paths: ${paths}`);
  const names = paths
    .filter((path) => path !== "/")
    .map((path) => escape(path.slice(1, splat ? -2 : undefined)));
  return `/(?:${names.join("|")})${splat ? "/.*" : paths.includes("/") ? "?" : ""}`;
}

export function vercelRoutes() {
  return [
    ...rules.map(({ paths, headers }) => ({ src: vercelSource(paths), headers, continue: true })),
    { handle: "filesystem" },
    { src: vercelSource(versioned.map((prefix) => `${prefix}*`)), ...missing },
  ];
}

// Cloudflare Workers static assets, Cloudflare Pages and Netlify read this file
// from the published directory.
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

// What Vercel documents for its toolbar and comments on preview deployments:
// https://vercel.com/docs/vercel-toolbar/managing-toolbar#using-a-content-security-policy
export const vercelToolbarSources = {
  "script-src": ["https://vercel.live"],
  "style-src": ["https://vercel.live"],
  "img-src": ["https://vercel.live", "https://vercel.com"],
  "font-src": ["https://vercel.live", "https://assets.vercel.com"],
  "connect-src": ["https://vercel.live", "wss://ws-us3.pusher.com"],
  "frame-src": ["https://vercel.live"],
};

// The inline scripts of a static export are known when it is written. Allow
// exactly those, the site's own files and nothing else. Styles stay open:
// Leaflet and React position elements through style attributes. A Vercel
// preview deployment also admits the toolbar Vercel injects there.
export function contentSecurityPolicy(scriptHashes, { vercelToolbar = false } = {}) {
  const directives = {
    "default-src": ["'self'"],
    "script-src": ["'self'", ...scriptHashes.map((hash) => `'sha256-${hash}'`)],
    "style-src": ["'self'", "'unsafe-inline'"],
    "img-src": ["'self'", "data:", "blob:"],
    "font-src": ["'self'"],
    "connect-src": ["'self'"],
    "manifest-src": ["'self'"],
    "worker-src": ["'self'"],
    "object-src": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
  };
  if (vercelToolbar)
    for (const [name, sources] of Object.entries(vercelToolbarSources))
      directives[name] = [...(directives[name] ?? []), ...sources];
  return Object.entries(directives)
    .map(([name, sources]) => `${name} ${sources.join(" ")}`)
    .join("; ");
}
