export function computeSpendDeviationRatio(amount: number, avg: number): number {
  if (!avg || avg <= 0) return 0;
  return Number((amount / avg).toFixed(2));
}
