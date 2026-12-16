const ETAPES = ['Envoyée', "Analyse par l'IA", 'Avis du praticien', 'Résultat lu']
const FAITES = { soumise: 1, analysee: 2, validee: 3, cloturee: 4 }

/** Où en est une analyse, en quatre étapes : faites (pleines), en cours (qui bat), à venir (vides). */
export default function SuiviAnalyse({ statut, grand = false }) {
  const faites = FAITES[statut] ?? 0
  const enCours = faites < ETAPES.length ? ETAPES[faites] : null
  return (
    <div>
      <ol className="flex items-center" aria-label={enCours ? `Étape en cours : ${enCours.toLowerCase()}` : 'Parcours terminé'}>
        {ETAPES.map((etape, rang) => {
          const faite = rang < faites
          const courante = rang === faites
          return (
            <li key={etape} className="flex items-center" title={etape}>
              {rang > 0 && (
                <span
                  className={`h-0.5 ${grand ? 'w-10' : 'w-4'} ${faite ? 'bg-current' : 'bg-current/25'}`}
                  aria-hidden="true"
                />
              )}
              <span
                className={`block rounded-full ${grand ? 'size-3.5' : 'size-2.5'} ${
                  faite ? 'bg-current' : courante ? 'pulsation border-2 border-current' : 'border border-current/40'
                }`}
              >
                <span className="sr-only">
                  {etape} : {faite ? 'faite' : courante ? 'en cours' : 'à venir'}
                </span>
              </span>
            </li>
          )
        })}
      </ol>
      {grand && enCours && <p className="mt-2 text-xs opacity-80">En cours : {enCours.toLowerCase()}</p>}
    </div>
  )
}
