export function formatMetric(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return val.toFixed(4);
}
