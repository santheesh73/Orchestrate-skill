import { readFileSync, writeFileSync } from "fs";

export function loadPrompt(path: string): string {
  return readFileSync(path, "utf8");
}
