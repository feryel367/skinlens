import { useState } from 'react'
import { pourcent } from '../../shared/format'
import { Coche } from '../../shared/ui/icones'
import JaugeLentille from '../../shared/ui/JaugeLentille'
import Segments from '../../shared/ui/Segments'
import { pointsSeuil } from './seuils'

const DOMAINES = { dermoscopique: 'Dermoscopie', smartphone: 'Smartphone' }

/** Courbe du compromis : plus le seuil monte, moins d'images sûres, mais plus justes. */
function Courbe({ points, choisi }) {
  const x = (i) => 14 + (i / Math.max(points.length - 1, 1)) * 278
  const y = (v) => 60 - v * 54
  const trace = (cle) => points.map((p, i) => `${x(i)},${y(p[cle])}`).join(' ')
  const i = points.findIndex((p) => p.seuil === choisi)
  return (
    <svg viewBox="0 0 300 72" className="h-auto w-full overflow-visible" aria-hidden="true">
      {[0, 0.5, 1].map((v) => (
        <g key={v}>
          <line x1="14" x2="292" y1={y(v)} y2={y(v)} className="stroke-base-300" strokeWidth="0.6" />
          <text x="10" y={y(v) + 1.5} textAnchor="end" className="fill-base-content/70" fontSize="5">
            {v * 100}
          </text>
        </g>
      ))}
      <line x1={x(i)} x2={x(i)} y1="6" y2="60" className="stroke-base-content/40" strokeWidth="0.4" strokeDasharray="1 1" />
      {[
        ['couverture', 'text-primary'],
        ['justesse', 'text-accent'],
      ].map(([cle, couleur]) => (
        <g key={cle} className={couleur}>
          <polyline points={trace(cle)} fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
          <circle cx={x(i)} cy={y(points[i][cle])} r="3.5" fill="currentColor" className="stroke-base-100" strokeWidth="1.2" />
        </g>
      ))}
      {points.map((p, k) => (
        <text key={p.seuil} x={x(k)} y="70" textAnchor="middle" className="fill-base-content/70" fontSize="5">
          {Math.round(p.seuil * 100)} %
        </text>
      ))}
    </svg>
  )
}

/** Couverture et justesse du modèle selon le seuil de confiance, sur son jeu de test. */
export default function SimulateurSeuil({ test, seuilEnService }) {
  const domaines = Object.keys(test ?? {}).filter((d) => pointsSeuil(test[d].par_seuil).length > 1)
  const [domaine, setDomaine] = useState(domaines.includes('dermoscopique') ? 'dermoscopique' : domaines[0])
  const points = pointsSeuil(test?.[domaine]?.par_seuil)
  const proche = (cible) => points.reduce((a, b) => (Math.abs(b.seuil - cible) < Math.abs(a.seuil - cible) ? b : a), points[0])
  const [seuil, setSeuil] = useState(() => proche(seuilEnService ?? 0.7)?.seuil)

  if (points.length < 2) {
    return <p className="text-sm text-base-content/70">Le rapport de ce modèle ne contient pas de mesures par seuil.</p>
  }
  const point = points.find((p) => p.seuil === seuil) ?? proche(seuil)
  const indice = points.indexOf(point)
  const enService = seuilEnService != null && Math.abs(point.seuil - seuilEnService) < 1e-9

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-base-content/70">Mesuré sur le jeu de test du modèle en service</p>
        {domaines.length > 1 && (
          <Segments
            libelle="Type d'image du test"
            valeur={domaine}
            onChange={setDomaine}
            options={domaines.map((d) => [d, DOMAINES[d] ?? d])}
          />
        )}
      </div>

      <div className="grid items-center gap-4 sm:grid-cols-[auto_1fr]">
        <ul className="flex justify-center gap-3">
          {[
            ['Couverture', point.couverture, 'var(--color-primary)', 'images avec réponse sûre'],
            ['Justesse', point.justesse, 'var(--color-accent)', 'sur ces images'],
          ].map(([libelle, valeur, couleur, aide]) => (
            <li key={libelle} className="flex flex-col items-center text-center" style={{ '--jauge': couleur }}>
              <JaugeLentille ratio={valeur} libelle={`${libelle} : ${pourcent(valeur)} ${aide}`} className="size-28 text-primary">
                <span className="text-xl font-semibold text-base-content tabular-nums">{pourcent(valeur)}</span>
              </JaugeLentille>
              <span className="mt-1 text-xs font-medium">{libelle}</span>
              <span className="text-[11px] text-base-content/70">{aide}</span>
            </li>
          ))}
        </ul>
        <div>
          <div className="mb-1 flex gap-4 text-xs text-base-content/70">
            <span className="flex items-center gap-1.5">
              <span className="h-0.5 w-3.5 rounded bg-primary" />
              Couverture
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-0.5 w-3.5 rounded bg-accent" />
              Justesse
            </span>
          </div>
          <Courbe points={points} choisi={point.seuil} />
        </div>
      </div>

      <div>
        <div className="flex items-baseline justify-between gap-2">
          <label htmlFor="seuil-simule" className="text-sm font-medium">
            Seuil de confiance : <span className="tabular-nums">{Math.round(point.seuil * 100)} %</span>
          </label>
          {enService ? (
            <span className="badge badge-sm badge-outline gap-1 text-base-content">
              <Coche className="size-3 text-success" />
              Seuil en service
            </span>
          ) : (
            seuilEnService != null && (
              <button type="button" className="link text-xs" onClick={() => setSeuil(proche(seuilEnService).seuil)}>
                Revenir au seuil en service ({Math.round(seuilEnService * 100)} %)
              </button>
            )
          )}
        </div>
        <input
          id="seuil-simule"
          type="range"
          min={0}
          max={points.length - 1}
          step={1}
          value={indice}
          aria-valuetext={`${Math.round(point.seuil * 100)} %`}
          onChange={(e) => setSeuil(points[Number(e.target.value)].seuil)}
          className="range range-primary range-sm mt-2 w-full"
        />
      </div>

      <p className="rounded-box bg-base-200 p-3 text-sm" aria-live="polite">
        À {Math.round(point.seuil * 100)} %, le modèle est sûr de lui pour <strong>{pourcent(point.couverture)}</strong> des
        images et a raison dans <strong>{pourcent(point.justesse)}</strong> de ces cas. Les{' '}
        {pourcent(1 - point.couverture)} restantes sont marquées incertaines et passent en tête de la file des praticiens.
      </p>
    </div>
  )
}
