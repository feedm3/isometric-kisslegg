// Search engines and link previews need one absolute address for the atlas.
// A deployment under another domain sets ATLAS_SITE_URL for its build.
export const siteUrl = (
  process.env.ATLAS_SITE_URL || "https://isometric-kisslegg.vercel.app"
).replace(/\/$/, "");
