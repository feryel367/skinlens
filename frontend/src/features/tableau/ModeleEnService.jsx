import { Link } from 'react-router'
import { formaterDate, pourcent } from '../../shared/format'
import JaugeLentille from '../../shared/ui/JaugeLentille'
import { mesuresEnService } from './mesures'

const ANNEAUX = [
  ['AUC macro', (m) => m.auc_macro, 'var(--color-primary)'],
  ['Balanced acc.', (m) => m.balanced_accuracy, 'var(--color-accent)'],
  ['Sensib. mélanome', (m) => m.melanome?.sensibilite, 'var(--color-error)'],
]

/** Le modèle qui analyse les images en ce moment, et ce qu'il vaut sur son jeu de test. */
export default function ModeleEnService({ versions }) {
  const enService = mesuresEnService(versions)
  if (!enService) return <p className="text-sm text-base-content/70">Aucun modèle en service : les analyses sont simulées.</p>
  const { active, domaine, mesures } = enService

  return (
    <div>
      <p className="flex flex-wrap items-baseline gap-x-2 text-sm">
        <span className="font-mono font-semibold text-primary">{active.version}</span>
        <span className="text-base-content/70">
          {active.architecture} · importé le {formaterDate(active.importe_le)} · {active.analyses} analyse
          {active.analyses > 1 && 's'}
        </span>
      </p>
      {mesures ? (
        <>
          <ul className="mt-4 grid grid-cols-3 gap-2 text-center text-primary">
            {ANNEAUX.map(([libelle, lire, couleur], rang) => {
              const valeur = lire(mesures)
              return (
                <li key={libelle} className="apparait flex flex-col items-center" style={{ '--rang': rang + 2, '--jauge': couleur }}>
                  <JaugeLentille ratio={valeur} libelle={`${libelle} : ${valeur == null ? 'non mesurée' : pourcent(valeur)}`} className="size-24">
                    <span className="text-base font-semibold text-base-content">{valeur == null ? '–' : pourcent(valeur)}</span>
                  </JaugeLentille>
                  <span className="mt-1 text-xs text-base-content/70">{libelle}</span>
                </li>
              )
            })}
          </ul>
          <p className="mt-3 text-xs text-base-content/70">
            Jeu de test {domaine} ({mesures.images} images), jamais vu à l'entraînement.
          </p>
        </>
      ) : (
        <p className="mt-3 text-sm text-base-content/70">Pas de mesures de test pour cette version.</p>
      )}
      <Link to="/espace/modeles" viewTransition className="link mt-2 inline-block text-sm">
        Toutes les versions
      </Link>
    </div>
  )
}
