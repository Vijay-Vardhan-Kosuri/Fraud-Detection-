export function countSelectedPermissions(selected: string[]): number {
  return new Set(selected).size;
}
