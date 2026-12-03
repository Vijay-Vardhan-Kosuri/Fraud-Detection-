export function formatShapDelta(value: number): string {
  return value >= 0 ? `+${value.toFixed(3)}` : value.toFixed(3);
}

export function isHighSeverity(level: string): boolean {
  return level === "HIGH" || level === "CRITICAL";
}
