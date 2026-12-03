export function formatMetric(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return val.toFixed(4);
}

export function formatPercentRate(val: number | null | undefined): string {
  if (val === null || val === undefined) return "N/A";
  return `${(val * 100).toFixed(2)}%`;
}
