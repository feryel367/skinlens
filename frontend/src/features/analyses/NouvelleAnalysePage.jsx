import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { useAction } from '../../shared/hooks/useAction'
import Attente from '../../shared/ui/Attente'
import BoutonConfirmation from '../../shared/ui/BoutonConfirmation'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import Etapes from '../../shared/ui/Etapes'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import { PARCOURS } from '../lesions/parcours'
import FormulaireImage from './FormulaireImage'
import PanneauConsentement from './PanneauConsentement'

export default function NouvelleAnalysePage() {
  const { id } = useParams()
  const appeler = useApi()
  const naviguer = useNavigate()
  const [parametres] = useSearchParams()
  // Arrivée juste après la création de la lésion : on montre la 2e étape du parcours.
  const premiere = parametres.has('premiere')
  const progression = premiere && <Etapes etapes={PARCOURS} courante={1} />
  const plusTard = premiere && (
    <Link to={`/espace/lesions/${id}`} viewTransition className="btn btn-ghost btn-sm">
      Plus tard
    </Link>
  )
  const { donnees: consentement, erreur, reessayer, recharger } = useRessource('/consentement/')
  const retrait = useAction(async () => {
    await appeler('/consentement/', { methode: 'DELETE' })
    recharger()
  })

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!consentement) return <Attente />

  if (!consentement.actif) {
    return (
      <>
        <EntetePage titre="Votre consentement">{plusTard}</EntetePage>
        {progression}
        <PanneauConsentement onDonne={recharger} />
      </>
    )
  }

  return (
    <>
      <EntetePage titre={premiere ? 'La photo de la lésion' : 'Ajouter une image'}>{plusTard}</EntetePage>
      {progression}
      <FormulaireImage lesionId={id} onEnvoye={() => naviguer(`/espace/lesions/${id}`, { replace: true })} />
      <div className="mt-12 border-t border-base-300 pt-6">
        <BoutonConfirmation
          libelle="Retirer mon consentement"
          question="Vous ne pourrez plus envoyer d'image. Vos images déjà envoyées restent supprimables depuis chaque lésion."
          onConfirmer={retrait.executer}
          disabled={retrait.enCours}
          className="btn btn-ghost btn-sm"
        />
        <ErreurFormulaire erreurs={retrait.erreurs} />
      </div>
    </>
  )
}
