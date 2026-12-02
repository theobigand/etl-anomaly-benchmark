const STOPS: Array<[number, [number, number, number]]> = [
  [0, [0, 32, 77]],
  [0.25, [49, 68, 107]],
  [0.5, [124, 123, 120]],
  [0.75, [188, 175, 111]],
  [1, [255, 233, 69]],
];

export function cividis(v: number): string {
  const clamped = Math.max(0, Math.min(1, v));
  for (let i = 0; i < STOPS.length - 1; i++) {
    const [a, ca] = STOPS[i];
    const [b, cb] = STOPS[i + 1];
    if (clamped <= b) {
      const t = (clamped - a) / (b - a);
      const r = Math.round(ca[0] + (cb[0] - ca[0]) * t);
      const g = Math.round(ca[1] + (cb[1] - ca[1]) * t);
      const bl = Math.round(ca[2] + (cb[2] - ca[2]) * t);
      return `#${r.toString(16).padStart(2, "0")}${g.toString(16).padStart(2, "0")}${bl
        .toString(16)
        .padStart(2, "0")}`;
    }
  }
  return "#ffe945";
}

export function textOnCividis(v: number): string {
  return v >= 0.52 ? "#111315" : "#ffffff";
}
