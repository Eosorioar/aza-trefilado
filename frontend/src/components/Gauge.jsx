/** Medidor semicircular del ángulo de salida (0–180°) con la zona aceptable. */
export default function Gauge({ angulo, min = 0, max = 90 }) {
  const polar = (grados, r) => {
    const rad = Math.PI - (grados * Math.PI) / 180;
    return [100 + r * Math.cos(rad), 100 - r * Math.sin(rad)];
  };
  const arco = (desde, hasta, r) => {
    const [x1, y1] = polar(desde, r);
    const [x2, y2] = polar(hasta, r);
    return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${r} ${r} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`;
  };
  const valor = Math.max(0, Math.min(180, Number(angulo) || 0));
  const [ax, ay] = polar(valor, 70);
  return (
    <svg className="gauge" viewBox="0 0 200 120" role="img" aria-label={`Ángulo de salida ${valor.toFixed(1)} grados`}>
      <path d={arco(0, 180, 80)} fill="none" stroke="#dfe4ec" strokeWidth="14" />
      <path d={arco(min, max, 80)} fill="none" stroke="#2e5395" strokeWidth="14" opacity="0.35" />
      <line x1="100" y1="100" x2={ax} y2={ay} stroke="#1f3864" strokeWidth="4" strokeLinecap="round" />
      <circle cx="100" cy="100" r="6" fill="#1f3864" />
      <text x="14" y="116" fontSize="11" fill="#4a5568">0°</text>
      <text x="168" y="116" fontSize="11" fill="#4a5568">180°</text>
    </svg>
  );
}
