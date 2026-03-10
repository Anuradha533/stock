export const pct = (v: number, digits = 2) => `${(v * 100).toFixed(digits)}%`;
export const num = (v?: number | null, digits = 2) => (v == null ? '-' : v.toFixed(digits));
