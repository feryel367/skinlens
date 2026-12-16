import { pourcent } from '../../shared/format'
import Compteur from '../../shared/ui/Compteur'
import { Alerte } from '../../shared/ui/icones'

const ETAPES = [
  ['soumise', 'Soumise', 'attend le modèle'],
  ['analysee', 'Analysée', 'attend un praticien'],
  ['validee', 'Validée', 'attend la lecture du patient'],
  ['cloturee', 'Clôturée', 'résultat lu, dossier figé'],
]

/** Le cycle de vie d'une analyse (diagramme d'états du rapport), avec où elles se trouvent. */
export default function Parcours({ parStatut, goulot }) {
  const total = Object.values(parStatut).reduce((a, b) => a + b, 0)
  return (
    <ol className="grid gap-px overflow-hidden rounded-box border border-base-300 bg-base-300 sm:grid-cols-4">
      {ETAPES.map(([cle, libelle, aide], rang) => (
        <li key={cle} className="relative bg-base-100 p-4">
          <p className="flex items-center gap-2 text-xs font-medium text-base-content/70">
            <span className="grid size-5 place-items-center rounded-full border border-base-300 text-[10px] tabular-nums">
              {rang + 1}
            </span>
            {libelle}
          </p>
          <p className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-semibold">
              <Compteur valeur={parStatut[cle]} />
            </span>
            <span className="text-xs tabular-nums text-base-content/70">{total ? pourcent(parStatut[cle] / total) : ''}</span>
          </p>
          <p className="text-xs text-base-content/70">{aide}</p>
          {goulot === cle && (
            <p className="mt-1 flex items-center gap-1 text-xs font-medium text-error">
              <Alerte /> Attente au-delà de 48 h
            </p>
          )}
          <div className="mt-3 h-1 rounded-full bg-base-200">
            <div
              className="etire h-full rounded-full bg-primary"
              style={{ width: `${total ? (parStatut[cle] / total) * 100 : 0}%`, '--rang': rang }}
            />
          </div>
          {rang < ETAPES.length - 1 && (
            // Le flux avance vers l'étape suivante : les analyses circulent d'un statut à l'autre.
            <svg
              viewBox="0 0 28 14"
              className="absolute top-1/2 -right-3.5 z-10 hidden h-3.5 w-7 -translate-y-1/2 rounded-full bg-base-100 text-primary sm:block"
              aria-hidden="true"
            >
              <line x1="3" y1="7" x2="20" y2="7" stroke="currentColor" strokeWidth="2" className="flux" />
              <path d="M18 3l5 4-5 4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          )}
        </li>
      ))}
    </ol>
  )
}
