import { useNavigate, useParams } from 'react-router'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import FormulaireLesion from './FormulaireLesion'

export default function ModifierLesionPage() {
  const { id } = useParams()
  const appeler = useApi()
  const naviguer = useNavigate()
  const { donnees: lesion, erreur, reessayer } = useRessource(`/lesions/${id}/`)

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!lesion) return <Attente />

  const modifier = async (corps) => {
    await appeler(`/lesions/${id}/`, { methode: 'PATCH', corps })
    void naviguer(`/espace/lesions/${id}`, { replace: true })
  }

  return (
    <>
      <EntetePage titre="Modifier la lésion" />
      <FormulaireLesion lesion={lesion} envoyer={modifier} libelle="Enregistrer" />
    </>
  )
}
