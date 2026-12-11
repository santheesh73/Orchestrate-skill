import { decide } from "../decide/engine";
import type { Observation } from "./schema";

export function runRow(observation: Observation): string {
  try {
    return decide(observation);
  } catch (error) {
    return `fallback:${String(error)}`;
  }
}

export function countEvidence(ids: readonly string[]): number {
  let total = 0;
  for (let i = 0; i < ids.length; i += 1) {
    total += ids[i] ? 1 : 0;
  }
  return total;
}
