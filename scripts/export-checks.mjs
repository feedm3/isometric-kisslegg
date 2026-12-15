import { createHash } from "node:crypto";
import { readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { contentSecurityPolicy } from "./hosting.mjs";

// Cloudflare's free static hosting accepts 20,000 files of at most 25 MiB each.
// Stop a build well before either, while there is still room to react.
export const exportLimits = { files: 19_500, fileBytes: 24 * 1024 * 1024 };

export function measureExport(directory) {
  const totals = { files: 0, bytes: 0, largest: { path: "", bytes: 0 } };
  const pending = [directory];
  for (let folder = pending.pop(); folder; folder = pending.pop()) {
    for (const entry of readdirSync(folder, { withFileTypes: true })) {
      const path = join(folder, entry.name);
      if (entry.isDirectory()) {
        pending.push(path);
        continue;
      }
      const { size } = statSync(path);
      totals.files++;
      totals.bytes += size;
      if (size > totals.largest.bytes) totals.largest = { path, bytes: size };
    }
  }
  return totals;
}

export function checkExport(totals, limits = exportLimits) {
  if (totals.files > limits.files)
    throw Error(
      `The export has ${totals.files} files. Static hosts with a 20,000-file limit need it at or below ${limits.files}.`,
    );
  if (totals.largest.bytes > limits.fileBytes)
    throw Error(
      `${totals.largest.path} has ${totals.largest.bytes} bytes. Static hosts with a 25 MiB file limit need every file at or below ${limits.fileBytes}.`,
    );
  return totals;
}

// A static host cannot attach a fresh nonce to each response. Hash the inline
// scripts Next.js wrote into this document and declare the policy inside it,
// ahead of everything it governs. The same file then works on every host.
// Vercel names the deployment it builds for in VERCEL_ENV. Only its preview
// deployments carry the toolbar, so only they admit it.
export function protectDocument(html, vercelEnvironment) {
  const hashes = new Set();
  for (const [, attributes, body] of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/g)) {
    if (/\ssrc=/.test(attributes) || !body) continue;
    hashes.add(createHash("sha256").update(body).digest("base64"));
  }
  const policy = contentSecurityPolicy([...hashes], {
    vercelToolbar: vercelEnvironment === "preview",
  });
  const charset = /<meta charSet="utf-8"\/>/i.exec(html);
  if (!charset || html.indexOf("<script") < charset.index)
    throw Error("Expected the charset declaration ahead of every script");
  const at = charset.index + charset[0].length;
  return `${html.slice(0, at)}<meta http-equiv="Content-Security-Policy" content="${policy}"/>${html.slice(at)}`;
}
