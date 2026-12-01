/** Optional media the deploy job copies into public/ before the build. */
import { existsSync } from "node:fs";
import path from "node:path";

export function publicFileExists(name: string, cwd: string = process.cwd()): boolean {
  return existsSync(path.join(cwd, "public", name));
}
