import { build } from "esbuild";
import { existsSync, mkdirSync, copyFileSync } from "node:fs";
for (const dir of ["reference-app/ui", "blackbox-platform/frontend"]) {
  if (!existsSync(dir + "/main.ts")) continue;
  mkdirSync(dir + "/dist", { recursive: true });
  for (const file of ["index.html", "styles.css"])
    copyFileSync(dir + "/" + file, dir + "/dist/" + file);
  await build({
    entryPoints: [dir + "/main.ts"],
    bundle: true,
    outfile: dir + "/dist/main.js",
    target: "es2022",
    minify: true,
    tsconfigRaw: { compilerOptions: { experimentalDecorators: true } },
  });
}
