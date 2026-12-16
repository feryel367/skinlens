import { useNavigate } from 'react-router'
import EntetePage from '../../shared/ui/EntetePage'
import Etapes from '../../shared/ui/Etapes'
import { useApi } from '../auth/useApi'
import FormulaireLesion from './FormulaireLesion'
import { PARCOURS } from './parcours'

export default function NouvelleLesionPage() {
  const appeler = useApi()
  const naviguer = useNavigate()

  // Une lésion se suit en photos : on enchaîne directement sur la première.
  const creer = async (corps) => {
    const lesion = await appeler('/lesions/', { methode: 'POST', corps })
    void naviguer(`/espace/lesions/${lesion.id}/analyses/nouvelle?premiere`, { replace: true })
  }

  return (
    <>
      <EntetePage titre="Nouvelle lésion" sousTitre="Où se trouve-t-elle, et depuis quand ?" />
      <Etapes etapes={PARCOURS} courante={0} />
      <FormulaireLesion envoyer={creer} libelle="Continuer : ajouter la photo" />
    </>
  )
}
