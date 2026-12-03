/** Order two cells: numbers by value, text by name with numeric parts in order. */
export function compareCells(a: number | string, b: number | string, down = false): number {
  const order =
    typeof a === "number" && typeof b === "number"
      ? a - b
      : String(a).localeCompare(String(b), undefined, { numeric: true });
  return down ? -order : order;
}
