export function formatShapDelta(value: number): string {
  return value >= 0 ? `+${value.toFixed(3)}` : value.toFixed(3);
}
