import { Link } from 'react-router'
import { LOCALISATIONS } from './localisations'

// Repères sur une silhouette de face (x autour de 60) et de dos (x autour de 180), viewBox 240 × 250.
const REPERES = {
  visage: [60, 24],
  cou: [60, 44],
  thorax: [60, 68],
  abdomen: [60, 104],
  bras: [27, 82],
  main: [26, 130],
  jambe: [48, 172],
  pied: [47, 228],
  cuir_chevelu: [180, 12],
  dos: [180, 84],
}

function Silhouette({ x }) {
  return (
    <g transform={`translate(${x} 0)`}>
      <ellipse cx="0" cy="22" rx="14" ry="17" />
      <rect x="-6" y="36" width="12" height="12" rx="3" />
      <rect x="-25" y="46" width="50" height="88" rx="15" />
      <rect x="-38" y="50" width="11" height="74" rx="5.5" />
      <rect x="27" y="50" width="11" height="74" rx="5.5" />
      <circle cx="-33" cy="130" r="6.5" />
      <circle cx="33" cy="130" r="6.5" />
      <rect x="-22" y="126" width="19" height="96" rx="8" />
      <rect x="3" y="126" width="19" height="96" rx="8" />
      <ellipse cx="-13" cy="228" rx="10" ry="5.5" />
      <ellipse cx="13" cy="228" rx="10" ry="5.5" />
    </g>
  )
}

const s = (n) => (n > 1 ? 's' : '')

/** Les lésions du patient placées sur le corps ; un point bat quand un nouvel avis l'attend. */
export default function CarteCorps({ lesions, aLire = new Set() }) {
  const parZone = {}
  for (const lesion of lesions) (parZone[lesion.localisation] ??= []).push(lesion)
  const autres = parZone.autre ?? []

  return (
    <figure>
      <div className="relative mx-auto aspect-[240/250] w-full max-w-xs">
        <svg viewBox="0 0 240 250" className="size-full" aria-hidden="true">
          <defs>
            <linearGradient id="argent-corps" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stopColor="oklch(96% 0.004 250)" />
              <stop offset="0.6" stopColor="oklch(87% 0.008 250)" />
              <stop offset="1" stopColor="oklch(92% 0.006 250)" />
            </linearGradient>
          </defs>
          <g fill="url(#argent-corps)" stroke="oklch(70% 0.01 250)" strokeWidth="0.8">
            <Silhouette x={60} />
            <Silhouette x={180} />
          </g>
          <g fontSize="9" fill="currentColor" opacity="0.7" textAnchor="middle">
            <text x="60" y="246">Face</text>
            <text x="180" y="246">Dos</text>
          </g>
        </svg>
        {Object.entries(REPERES).map(([zone, [x, y]], rang) => {
          const ici = parZone[zone]
          if (!ici) return null
          const nouveau = ici.some((lesion) => aLire.has(lesion.id))
          const libelle = `${LOCALISATIONS[zone]} : ${ici.length} lésion${s(ici.length)}${nouveau ? ', nouvel avis' : ''}`
          return (
            <Link
              key={zone}
              to={ici.length === 1 ? `/espace/lesions/${ici[0].id}` : '/espace/lesions'}
              viewTransition
              aria-label={libelle}
              title={libelle}
              style={{ left: `${(x / 240) * 100}%`, top: `${(y / 250) * 100}%`, '--rang': rang }}
              className="apparait group absolute grid size-6 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full focus-visible:outline-2 focus-visible:outline-primary"
            >
              <span
                className={`grid size-4 place-items-center rounded-full text-[9px] font-semibold text-primary-content ring-2 ring-base-100 transition-transform group-hover:scale-125 ${
                  nouveau ? 'pulsation bg-success text-success' : 'bg-primary'
                }`}
              >
                <span className={nouveau ? 'text-success-content' : ''}>{ici.length > 1 ? ici.length : ''}</span>
              </span>
            </Link>
          )
        })}
      </div>
      <figcaption className="mt-2 flex flex-wrap justify-center gap-x-4 gap-y-1 text-xs text-base-content/70">
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-primary" /> Lésion suivie
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-success" /> Nouvel avis à lire
        </span>
        {autres.length > 0 && (
          <span>
            Autre zone : {autres.length} lésion{s(autres.length)}
          </span>
        )}
      </figcaption>
    </figure>
  )
}
