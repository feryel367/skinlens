import { formaterDate } from '../../shared/format'

export default function AvisPraticien({ validation }) {
  const { classe, est_correction: correction, commentaire, praticien, valide_le: le } = validation
  return (
    <div className="mt-2 border-l-2 border-primary pl-3">
      <p className="text-sm text-base-content/70">
        Avis du praticien{correction && ', qui corrige le modèle'}
      </p>
      <p className="font-medium">{classe.libelle}</p>
      {classe.est_maligne && <p className="text-sm text-error">À montrer rapidement à un médecin.</p>}
      {commentaire && <p className="mt-1 whitespace-pre-line text-sm">{commentaire}</p>}
      <p className="mt-1 text-xs text-base-content/70">
        {praticien}, le {formaterDate(le)}
      </p>
    </div>
  )
}
