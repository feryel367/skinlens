import { pourcent } from '../../shared/format'

/** Teinte unique : plus la case est marquée, plus elle compte d'analyses. Part plafonnée à 66 %
 *  en clair (texte foncé à 4,8:1 au moins, WCAG AA) ; le thème sombre la réduit (classe case-matrice). */
function fond(nombre, max) {
  if (nombre === 0) return undefined
  return { '--part': Math.round(12 + (nombre / max) * 54) }
}

const LEGENDE =
  'Lignes : classe retenue par le praticien. Colonnes : classe prédite par le modèle. La diagonale (cases grisées) compte les accords.'

export default function MatriceConfusion({ classes, matrice, legende = LEGENDE, vide }) {
  const max = Math.max(...matrice.flat())
  if (max === 0) {
    return (
      <p className="text-sm text-base-content/70">
        {vide ?? 'Aucune analyse validée sur cette période : la matrice se remplit avec les avis des praticiens.'}
      </p>
    )
  }

  return (
    <figure>
      <figcaption id="legende-matrice" className="mb-3 text-xs text-base-content/70">
        {legende}
      </figcaption>
      {/* Sur écran étroit, la matrice défile : la zone doit être atteignable au clavier (WCAG 2.1.1). */}
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Matrice de confusion, défilement horizontal">
        <table aria-describedby="legende-matrice" className="table table-xs w-full text-center">
          <thead>
            <tr>
              <th scope="col">
                <span className="sr-only">Retenue \ Prédite</span>
              </th>
              {classes.map((c) => (
                <th key={c.code} scope="col" title={c.libelle} className="w-10 font-mono">
                  {c.code}
                </th>
              ))}
              <th scope="col" className="text-xs">Rappel</th>
            </tr>
          </thead>
          <tbody>
            {matrice.map((ligne, i) => {
              const total = ligne.reduce((a, b) => a + b, 0)
              return (
                <tr key={classes[i].code}>
                  <th scope="row" className="whitespace-nowrap text-left text-xs font-normal">
                    {classes[i].libelle}
                  </th>
                  {ligne.map((nombre, j) => (
                    <td
                      key={classes[j].code}
                      title={`Retenue ${classes[i].libelle}, prédite ${classes[j].libelle} : ${nombre}`}
                      style={{ ...fond(nombre, max), '--rang': i + j }}
                      className={`estompe w-10 border border-base-200 tabular-nums ${nombre ? 'case-matrice' : i === j ? 'bg-base-200' : ''}`}
                    >
                      {nombre || ''}
                    </td>
                  ))}
                  <td className="tabular-nums text-base-content/70">
                    {total ? pourcent(ligne[i] / total) : '–'}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </figure>
  )
}
