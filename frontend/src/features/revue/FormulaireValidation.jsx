import { useState } from 'react'
import { useSoumission } from '../../shared/hooks/useAction'
import Champ from '../../shared/ui/Champ'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { useApi } from '../auth/useApi'

/** RM4 : confirmer ou corriger. Corriger exige un commentaire, ici comme côté serveur. */
export default function FormulaireValidation({ analyse, classes, onValide }) {
  const appeler = useApi()
  const predite = analyse.resultat.classe.code
  const [classe, setClasse] = useState(predite)
  const correction = classe !== predite
  const { erreurs, enCours, soumettre } = useSoumission(async (corps) => {
    await appeler(`/revue/analyses/${analyse.id}/validation/`, { methode: 'POST', corps })
    onValide()
  })

  return (
    <form onSubmit={soumettre} className="space-y-5">
      <Champ
        as="select"
        nom="classe"
        libelle="Classe retenue"
        value={classe}
        onChange={(evenement) => setClasse(evenement.target.value)}
        erreurs={erreurs}
      >
        {classes.map(({ code, libelle }) => (
          <option key={code} value={code}>
            {libelle}
            {code === predite ? ' (proposée par le modèle)' : ''}
          </option>
        ))}
      </Champ>
      <Champ
        as="textarea"
        nom="commentaire"
        libelle={correction ? 'Commentaire (obligatoire pour corriger)' : 'Commentaire (facultatif)'}
        required={correction}
        maxLength={2000}
        rows={3}
        erreurs={erreurs}
      />
      <ErreurFormulaire erreurs={erreurs} />
      <button type="submit" disabled={enCours} className="btn btn-primary">
        {correction ? 'Corriger et valider' : 'Confirmer la prédiction'}
      </button>
    </form>
  )
}
