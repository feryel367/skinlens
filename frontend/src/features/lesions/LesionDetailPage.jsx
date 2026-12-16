import { Link, useNavigate, useParams } from 'react-router'
import { formaterDate } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import Attente from '../../shared/ui/Attente'
import BoutonConfirmation from '../../shared/ui/BoutonConfirmation'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import Panneau from '../../shared/ui/Panneau'
import ListeAnalyses from '../analyses/ListeAnalyses'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import EvolutionLesion from './EvolutionLesion'
import { LOCALISATIONS } from './localisations'

export default function LesionDetailPage() {
  const { id } = useParams()
  const appeler = useApi()
  const naviguer = useNavigate()
  const { donnees: lesion, erreur, reessayer, recharger } = useRessource(`/lesions/${id}/`)
  const suppression = useAction(async () => {
    await appeler(`/lesions/${id}/`, { methode: 'DELETE' })
    void naviguer('/espace/lesions', { replace: true })
  })

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!lesion) return <Attente />

  return (
    <>
      <EntetePage titre={LOCALISATIONS[lesion.localisation]} sousTitre={`Lésion suivie depuis le ${formaterDate(lesion.cree_le)}`}>
        <div className="flex gap-2">
          <Link to={`/espace/lesions/${id}/modifier`} viewTransition className="btn btn-sm">
            Modifier
          </Link>
          <BoutonConfirmation
            libelle="Supprimer"
            question="Supprimer définitivement cette lésion ?"
            onConfirmer={suppression.executer}
            disabled={suppression.enCours}
            className="btn btn-sm btn-ghost text-error"
          />
        </div>
      </EntetePage>
      <ErreurFormulaire erreurs={suppression.erreurs} />
      <Panneau titre="Informations">
      <dl className="grid gap-4 sm:grid-cols-2">
        <div>
          <dt className="text-xs text-base-content/70">Date d'apparition</dt>
          <dd>{lesion.date_apparition ? formaterDate(lesion.date_apparition) : 'Non renseignée'}</dd>
        </div>
        <div>
          <dt className="text-xs text-base-content/70">Description</dt>
          <dd className="whitespace-pre-line">{lesion.description || 'Aucune'}</dd>
        </div>
      </dl>
      </Panneau>
      <EvolutionLesion key={lesion.nombre_analyses} lesionId={id} />
      <ListeAnalyses lesionId={id} onChange={recharger} />
    </>
  )
}
