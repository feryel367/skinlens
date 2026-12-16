import { pourcent } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { useApi } from '../auth/useApi'
import AvisPraticien from './AvisPraticien'
import Probabilites from './Probabilites'
import ZoneAnalysee from './ZoneAnalysee'
import { analysePrevue } from './enCours'

export default function ResultatAnalyse({ analyse, onChange }) {
  const appeler = useApi()
  const relance = useAction(async () => {
    await appeler(`/analyses/${analyse.id}/relancer/`, { methode: 'POST' })
    onChange()
  })

  if (analysePrevue(analyse)) {
    return (
      <p className="mt-2 flex items-center gap-2 text-sm" role="status">
        <span className="loading loading-dots loading-sm text-primary" aria-hidden="true" />
        Analyse en cours par le modèle…
      </p>
    )
  }

  if (analyse.statut === 'soumise') {
    return (
      <div className="mt-2">
        <p className="text-sm">Analyse en attente : le service est momentanément indisponible.</p>
        <button onClick={relance.executer} disabled={relance.enCours} className="btn btn-outline btn-xs mt-1">
          Relancer l'analyse
        </button>
        <ErreurFormulaire erreurs={relance.erreurs} />
      </div>
    )
  }

  if (!analyse.resultat) {
    return (
      <p className="mt-2 text-sm">
        <span className="badge badge-warning badge-sm mr-2">Incertain</span>
        Confiance insuffisante : un praticien doit examiner cette image.
      </p>
    )
  }

  const { classe, probabilites } = analyse.resultat
  return (
    <div className="mt-2">
      {analyse.modele === 'simulation' && (
        <span className="badge badge-warning badge-sm">Simulation, sans valeur médicale</span>
      )}
      {analyse.validation && <AvisPraticien validation={analyse.validation} />}
      <p className="mt-2 text-sm text-base-content/70">Les 3 classes les plus probables selon le modèle :</p>
      <ol className="mt-1 flex flex-wrap gap-2 text-sm">
        {probabilites.slice(0, 3).map((ligne, rang) => (
          <li
            key={ligne.classe}
            className={`rounded-box border px-2.5 py-1 ${rang === 0 ? 'border-primary/40 bg-primary/5 font-medium' : 'border-base-300'}`}
          >
            {ligne.classe} <span className="tabular-nums text-base-content/70">{pourcent(ligne.valeur)}</span>
          </li>
        ))}
      </ol>
      <p className="mt-1 text-xs text-base-content/70">
        Ces scores mesurent la confiance du modèle, pas une probabilité médicale.
      </p>
      {!analyse.validation && classe.est_maligne && (
        <p className="text-sm text-error">À montrer rapidement à un médecin.</p>
      )}
      <details className="mt-1 text-sm">
        <summary className="cursor-pointer text-base-content/70">Détail des probabilités</summary>
        <div className="mt-2">
          <Probabilites probabilites={probabilites} />
        </div>
      </details>
      <ZoneAnalysee id={analyse.id} />
    </div>
  )
}
