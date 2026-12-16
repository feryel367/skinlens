import { Coche } from './icones'

/** Indicateur de progression d'un parcours en plusieurs écrans. */
export default function Etapes({ etapes, courante }) {
  return (
    <ol className="mb-6 flex items-center gap-3 text-sm" aria-label="Progression">
      {etapes.map((etape, rang) => {
        const faite = rang < courante
        return (
          <li key={etape} className="flex items-center gap-3" aria-current={rang === courante ? 'step' : undefined}>
            <span
              className={`grid size-6 place-items-center rounded-full text-xs font-semibold ${
                rang <= courante ? 'bg-primary text-primary-content' : 'border border-base-300 text-base-content/70'
              }`}
            >
              {faite ? <Coche className="size-3.5" /> : rang + 1}
            </span>
            <span className={rang === courante ? 'font-medium' : 'text-base-content/70'}>{etape}</span>
            {rang < etapes.length - 1 && <span className="h-px w-8 bg-base-300" aria-hidden="true" />}
          </li>
        )
      })}
    </ol>
  )
}
