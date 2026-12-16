/** Mini-courbe sans axe : on y lit une tendance, pas une valeur (la valeur est à côté). */
export default function Sparkline({ valeurs, className = 'h-8 w-24' }) {
  if (valeurs.length < 2) return null
  const max = Math.max(1, ...valeurs)
  const points = valeurs.map((v, i) => [(i / (valeurs.length - 1)) * 100, 30 - (v / max) * 26])
  const ligne = points.map(([x, y]) => `${x},${y}`).join(' ')
  const [dx, dy] = points.at(-1)

  return (
    <svg viewBox="0 0 100 32" preserveAspectRatio="none" className={`devoile overflow-visible text-primary ${className}`} aria-hidden="true">
      <polygon points={`0,32 ${ligne} 100,32`} fill="currentColor" opacity="0.1" />
      <polyline points={ligne} fill="none" stroke="currentColor" strokeWidth="1.5" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
      <circle cx={dx} cy={dy} r="2.5" fill="currentColor" vectorEffect="non-scaling-stroke" />
    </svg>
  )
}
