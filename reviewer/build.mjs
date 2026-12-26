/** One file with all that it needs, for the add-on to run as it is. It is committed, like the page:
 * what is on a device was built here, and nothing is fetched there. */

import { build } from "esbuild";
import { writeFileSync } from "node:fs";

const out = "../private_source_manager/app/psm/reviewer";
const done = await build({
  entryPoints: { reviewer: "src/main.ts" },
  outdir: out,
  outExtension: { ".js": ".mjs" },
  bundle: true,
  platform: "node",
  target: "node22",
  format: "esm",
  minifySyntax: true,
  minifyWhitespace: true, // without the comments of others
  lineLimit: 120,
  legalComments: "none",
  metafile: true,
  banner: { js: 'import { createRequire } from "node:module"; const require = createRequire(import.meta.url);' },
  logLevel: "warning",
});
const packages = new Set(
  Object.keys(done.metafile.inputs)
    .map((path) => path.match(/node_modules\/((?:@[^/]+\/)?[^/]+)/)?.[1])
    .filter(Boolean),
);
writeFileSync(`${out}/packages.txt`, `${[...packages].sort().join("\n")}\n`);
