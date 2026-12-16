import { useState } from 'react'
import { pourcent } from '../../shared/format'

const L = 600 // repère du dessin, mis à l'échelle par le navigateur
const H = 170
const MARGE = { haut: 12, droite: 72, bas: 22, gauche: 44 }

/** Une courbe par série, une seule échelle verticale ; survol : valeurs de l'époque. */
function Graphique({ titre, series, format, epoques, frontiere, retenue }) {
  const [survol, setSurvol] = useState(null)
  const valeurs = series.flatMap((s) => s.valeurs)
  const [bas, haut] = [Math.min(...valeurs), Math.max(...valeurs)]
  const marge = (haut - bas) * 0.1 || 0.05
  const [min, max] = [bas - marge, haut + marge]
  const x = (i) => MARGE.gauche + (epoques > 1 ? (i / (epoques - 1)) * (L - MARGE.gauche - MARGE.droite) : 0)
  const y = (v) => MARGE.haut + (1 - (v - min) / (max - min)) * (H - MARGE.haut - MARGE.bas)
  const pas = (L - MARGE.gauche - MARGE.droite) / Math.max(epoques - 1, 1)

  return (
    <figure>
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
        <figcaption className="text-sm font-medium">{titre}</figcaption>
        {series.length > 1 && (
          <div className="flex gap-4 text-xs text-base-content/70">
            {series.map((s) => (
              <span key={s.nom} className="flex items-center gap-1.5">
                <svg width="16" height="4" aria-hidden="true" className={s.couleur}>
                  <line x1="0" y1="2" x2="16" y2="2" stroke="currentColor" strokeWidth="2" strokeDasharray={s.tirets ? '4 3' : undefined} />
                </svg>
                {s.nom}
              </span>
            ))}
          </div>
        )}
      </div>
      <p className="h-4 text-xs tabular-nums text-base-content/70" aria-live="polite">
        {survol != null &&
          `Époque ${survol + 1} : ${series.map((s) => `${s.nom.toLowerCase()} ${format(s.valeurs[survol])}`).join(' · ')}`}
      </p>
      <svg viewBox={`0 0 ${L} ${H}`} className="w-full max-w-[600px]" role="img" aria-label={titre} onMouseLeave={() => setSurvol(null)}>
        {[min + marge, (min + max) / 2, max - marge].map((v, rang) => (
          <g key={rang} className="text-base-content/70">
            <line x1={MARGE.gauche} x2={L - MARGE.droite} y1={y(v)} y2={y(v)} className="stroke-base-300" />
            <text x={MARGE.gauche - 6} y={y(v) + 4} textAnchor="end" fontSize="11" fill="currentColor">
              {format(v)}
            </text>
          </g>
        ))}
        {frontiere > 0 && (
          <g className="text-base-content/70">
            <line x1={x(frontiere - 0.5)} x2={x(frontiere - 0.5)} y1={MARGE.haut} y2={H - MARGE.bas} stroke="currentColor" strokeDasharray="2 3" />
            <text x={x(frontiere - 0.5) + 4} y={MARGE.haut + 10} fontSize="11" fill="currentColor">
              fine-tuning
            </text>
          </g>
        )}
        {survol != null && <line x1={x(survol)} x2={x(survol)} y1={MARGE.haut} y2={H - MARGE.bas} className="stroke-base-content/30" />}
        {series.map((s) => (
          <g key={s.nom} className={s.couleur}>
            <polyline
              points={s.valeurs.map((v, i) => `${x(i)},${y(v)}`).join(' ')}
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
              strokeDasharray={s.tirets ? '6 4' : undefined}
            />
            {/* Étiquette directe en bout de courbe : l'identité ne repose pas que sur la couleur. */}
            <text x={x(epoques - 1) + 6} y={y(s.valeurs.at(-1)) + 4} fontSize="11" className="fill-base-content/70">
              {s.court ?? s.nom}
            </text>
            {survol != null && <circle cx={x(survol)} cy={y(s.valeurs[survol])} r="4" fill="currentColor" className="stroke-base-100" strokeWidth="2" />}
          </g>
        ))}
        {retenue != null && (
          <g className={series[0].couleur}>
            <circle cx={x(retenue)} cy={y(series[0].valeurs[retenue])} r="5" fill="currentColor" className="stroke-base-100" strokeWidth="2" />
          </g>
        )}
        <text x={MARGE.gauche} y={H - 4} fontSize="11" className="fill-base-content/70">
          époque 1
        </text>
        <text x={L - MARGE.droite} y={H - 4} fontSize="11" textAnchor="end" className="fill-base-content/70">
          {epoques}
        </text>
        {Array.from({ length: epoques }, (_, i) => (
          <rect
            key={i}
            x={x(i) - pas / 2}
            y={0}
            width={pas}
            height={H}
            fill="transparent"
            tabIndex={0}
            role="img"
            aria-label={`Époque ${i + 1}`}
            onMouseEnter={() => setSurvol(i)}
            onFocus={() => setSurvol(i)}
          />
        ))}
      </svg>
    </figure>
  )
}

/** Courbes d'apprentissage : perte (entraînement / validation) et balanced accuracy de validation. */
export default function Courbes({ historique }) {
  const epoques = historique.length
  const frontiere = historique.findIndex((h) => h.phase !== historique[0].phase)
  const fines = historique.map((h, i) => [h.ba_val, i]).filter(([, i]) => i >= Math.max(frontiere, 0))
  const retenue = fines.reduce((a, b) => (b[0] > a[0] ? b : a))[1] // l'entraînement garde la meilleure BA

  return (
    <div className="space-y-4">
      {/* Côte à côte : chaque dessin garde sa taille naturelle (texte lisible, pas agrandi). */}
      <div className="grid gap-6 lg:grid-cols-2">
      <Graphique
        titre="Perte (entropie croisée)"
        epoques={epoques}
        frontiere={frontiere}
        format={(v) => v.toFixed(2)}
        series={[
          { nom: 'Entraînement', court: 'entr.', valeurs: historique.map((h) => h.perte_train), couleur: 'text-primary' },
          { nom: 'Validation', court: 'val.', valeurs: historique.map((h) => h.perte_val), couleur: 'text-accent', tirets: true },
        ]}
      />
      <Graphique
        titre="Balanced accuracy de validation (point : époque gardée)"
        epoques={epoques}
        frontiere={frontiere}
        retenue={retenue}
        format={pourcent}
        series={[{ nom: 'BA validation', court: 'BA', valeurs: historique.map((h) => h.ba_val), couleur: 'text-primary' }]}
      />
      </div>
      <p className="text-xs text-base-content/70">
        Quand la perte de validation remonte alors que celle d'entraînement baisse encore, le modèle sur-apprend :
        l'arrêt anticipé garde l'époque à la meilleure balanced accuracy.
      </p>
      <details className="text-sm">
        <summary className="cursor-pointer text-xs text-base-content/70">Voir les valeurs en tableau</summary>
        <table className="table table-xs mt-2 w-auto">
          <thead>
            <tr>
              <th>Époque</th>
              <th>Phase</th>
              <th className="text-right">Perte entr.</th>
              <th className="text-right">Perte val.</th>
              <th className="text-right">BA val.</th>
            </tr>
          </thead>
          <tbody>
            {historique.map((h, i) => (
              <tr key={i} className={i === retenue ? 'font-semibold' : ''}>
                <td className="tabular-nums">
                  {i + 1}
                  {i === retenue && ' (gardée)'}
                </td>
                <td>{h.phase === 'fine' ? 'fine-tuning' : 'tête'}</td>
                <td className="text-right tabular-nums">{h.perte_train.toFixed(3)}</td>
                <td className="text-right tabular-nums">{h.perte_val.toFixed(3)}</td>
                <td className="text-right tabular-nums">{pourcent(h.ba_val)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}
