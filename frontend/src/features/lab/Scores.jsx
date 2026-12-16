import { pourcent } from '../../shared/format'

const RANGS = ['1re', '2e', '3e']

/** Top-3 en tête, puis les 7 scores sur une même échelle, avec le seuil de confiance (RM2). */
export default function Scores({ scores, seuil, simule }) {
  return (
    <div className="space-y-5">
      <ol className="grid gap-3 sm:grid-cols-3">
        {scores.slice(0, 3).map((score, rang) => (
          <li
            key={score.code}
            className={`rounded-box border p-3 ${rang === 0 ? 'border-primary/40 bg-primary/5' : 'border-base-300'}`}
          >
            <p className="text-xs text-base-content/70">{RANGS[rang]} classe</p>
            <p className="mt-0.5 font-medium">{score.libelle}</p>
            <p className="text-2xl font-semibold">{pourcent(score.valeur)}</p>
          </li>
        ))}
      </ol>

      <div>
        <div className="relative space-y-1.5">
          {scores.map((score) => (
            <div key={score.code} className="grid grid-cols-[10rem_1fr_3rem] items-center gap-3 text-sm">
              <span className="truncate">{score.libelle}</span>
              <div className="h-2 rounded-full bg-base-200">
                <div className="h-full rounded-full bg-primary/80" style={{ width: `${score.valeur * 100}%` }} />
              </div>
              <span className="text-right tabular-nums text-base-content/70">{pourcent(score.valeur)}</span>
            </div>
          ))}
          <div className="pointer-events-none absolute inset-y-0 left-[10.75rem] right-[3.75rem]" aria-hidden="true">
            <span className="absolute inset-y-0 w-px bg-warning" style={{ left: `${seuil * 100}%` }} />
          </div>
        </div>
        <p className="mt-2 flex items-center gap-1.5 text-xs text-base-content/70">
          <span className="h-3 w-px bg-warning" /> Seuil de confiance {pourcent(seuil)} : en dessous, la prédiction est
          marquée incertaine et cachée au patient (RM2).
        </p>
      </div>
      <p className="text-xs text-base-content/70">
        {simule
          ? 'Scores tirés au hasard par le moteur simulé : ils ne disent rien de la lésion.'
          : 'Scores calibrés (temperature scaling) : ils restent la confiance du modèle, pas une probabilité médicale.'}
      </p>
    </div>
  )
}
