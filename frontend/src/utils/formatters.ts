export function formatRiskScore(score: number): string {
  return `${Math.min(100, Math.max(0, score)).toFixed(1)} / 100`;
}

export function formatTimestamp(iso: string): string {
  return new Date(iso).toLocaleString();
}
