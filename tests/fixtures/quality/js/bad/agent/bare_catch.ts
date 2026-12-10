export function parseAmount(raw: string): number {
  try {
    return Number(raw);
  } catch (error) {}
  return 0;
}
