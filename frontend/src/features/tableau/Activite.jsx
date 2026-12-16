import { useState } from 'react'
import { formaterDate } from '../../shared/format'
import { joursContinus } from './jours'

/** Graduation lisible : 1, 2, 5, 10, 20, 50... au-dessus du maximum. */
function plafond(max) {
  const puissance = 10 ** Math.floor(Math.log10(Math.max(max, 1)))
  return [1, 2, 5, 10].map((m) => m * puissance).find((v) => v >= max)
}

function Legende({ couleur, forme, children }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className={`${couleur} ${forme === 'barre' ? 'h-2.5 w-2.5 rounded-sm' : 'h-0.5 w-3.5 rounded'}`} />
      {children}
    </span>
  )
}

/** Deux séries de même unité (des analyses) sur un seul axe : barres = reçues, ligne = validées. */
export default function Activite({ parJour, debut }) {
  const jours = joursContinus(parJour, debut)
  const [survol, setSurvol] = useState(null)
  if (jours.length === 0) return <p className="text-sm text-base-content/70">Aucune activité sur cette période.</p>

  const haut = plafond(Math.max(...jours.flatMap((j) => [j.recues, j.validees])))
  const graduations = [haut, haut / 2, 0]
  const y = (valeur) => 100 - (valeur / haut) * 100
  const ligne = jours.map((j, i) => `${i + 0.5},${y(j.validees)}`).join(' ')
  const totalRecues = jours.reduce((s, j) => s + j.recues, 0)
  const totalValidees = jours.reduce((s, j) => s + j.validees, 0)

  return (
    <figure>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs text-base-content/70">
        <div className="flex gap-4">
          <Legende couleur="bg-primary/70" forme="barre">
            Reçues · {totalRecues}
          </Legende>
          <Legende couleur="bg-accent" forme="ligne">
            Validées · {totalValidees}
          </Legende>
        </div>
        <p className="h-4 tabular-nums" aria-live="polite">
          {survol && `${formaterDate(survol.jour)} : ${survol.recues} reçue(s), ${survol.validees} validée(s)`}
        </p>
      </div>
      <div className="grid grid-cols-[2rem_1fr] gap-2">
        <div className="flex h-52 flex-col justify-between text-right text-xs tabular-nums text-base-content/70">
          {graduations.map((g) => (
            <span key={g} className="-my-2">
              {g}
            </span>
          ))}
        </div>
        <div className="relative h-52" onMouseLeave={() => setSurvol(null)}>
          {graduations.map((g) => (
            <div key={g} className="absolute inset-x-0 border-t border-base-300" style={{ top: `${y(g)}%` }} />
          ))}
          <div className="relative flex h-full items-end gap-[3px]">
            {jours.map((j, rang) => (
              <div
                key={j.jour}
                tabIndex={0}
                role="img"
                aria-label={`${formaterDate(j.jour)} : ${j.recues} reçues, ${j.validees} validées`}
                onMouseEnter={() => setSurvol(j)}
                onFocus={() => setSurvol(j)}
                className={`flex h-full min-w-0 flex-1 items-end rounded-sm outline-none ${survol === j ? 'bg-base-200' : ''}`}
              >
                <div
                  className={`pousse w-full rounded-t-[3px] transition-colors ${survol === j ? 'bg-primary' : 'bg-primary/70'}`}
                  style={{ height: `${(j.recues / haut) * 100}%`, '--rang': rang }}
                />
              </div>
            ))}
          </div>
          <svg
            viewBox={`0 0 ${jours.length} 100`}
            preserveAspectRatio="none"
            className="devoile pointer-events-none absolute inset-0 size-full overflow-visible text-accent"
            aria-hidden="true"
          >
            <polyline
              points={ligne}
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
        </div>
        <span />
        <figcaption className="flex justify-between text-xs tabular-nums text-base-content/70">
          <span>{formaterDate(jours[0].jour)}</span>
          <span>{formaterDate(jours.at(-1).jour)}</span>
        </figcaption>
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-xs text-base-content/70">Voir les valeurs en tableau</summary>
        <table className="table table-xs mt-2 w-auto">
          <thead>
            <tr>
              <th>Jour</th>
              <th className="text-right">Reçues</th>
              <th className="text-right">Validées</th>
            </tr>
          </thead>
          <tbody>
            {jours
              .filter((j) => j.recues || j.validees)
              .map((j) => (
                <tr key={j.jour}>
                  <td>{formaterDate(j.jour)}</td>
                  <td className="text-right tabular-nums">{j.recues}</td>
                  <td className="text-right tabular-nums">{j.validees}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </figure>
  )
}
