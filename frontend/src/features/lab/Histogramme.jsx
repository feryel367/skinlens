/** Trois canaux, trois couleurs qui portent leur sens (rouge, vert, bleu), sur un même axe. */
const CANAUX = [
  ['r', 'Rouge', '#d0453b'],
  ['g', 'Vert', '#3f9a5c'],
  ['b', 'Bleu', '#3b6fd0'],
]

export default function Histogramme({ histogramme }) {
  const max = Math.max(...Object.values(histogramme).flat())
  const points = (valeurs) =>
    valeurs.map((v, i) => `${(i / (valeurs.length - 1)) * 100},${100 - (v / max) * 96}`).join(' ')

  return (
    <figure>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="h-28 w-full border-b border-base-300" aria-hidden="true">
        {CANAUX.map(([cle, , couleur]) => (
          <polyline
            key={cle}
            points={points(histogramme[cle])}
            fill="none"
            stroke={couleur}
            strokeWidth="1.5"
            vectorEffect="non-scaling-stroke"
            strokeLinejoin="round"
          />
        ))}
      </svg>
      <figcaption className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs text-base-content/70">
        <span>Sombre</span>
        <span className="flex gap-3">
          {CANAUX.map(([cle, nom, couleur]) => (
            <span key={cle} className="flex items-center gap-1">
              <span className="h-0.5 w-3 rounded" style={{ background: couleur }} />
              {nom}
            </span>
          ))}
        </span>
        <span>Clair</span>
      </figcaption>
    </figure>
  )
}
