import { Link, useParams } from 'react-router'
import { formaterDate, formaterDateHeure, STATUTS, TYPES_IMAGE } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import Panneau from '../../shared/ui/Panneau'
import AvisPraticien from '../analyses/AvisPraticien'
import Probabilites from '../analyses/Probabilites'
import Figure from '../analyses/ImageProtegee'
import { useRessource } from '../auth/useRessource'
import { LOCALISATIONS } from '../lesions/localisations'
import Conversation from '../messagerie/Conversation'
import FormulaireValidation from './FormulaireValidation'
import PredictionCourte from './PredictionCourte'

function Info({ terme, children, className }) {
  return (
    <div className={className}>
      <dt className="text-xs text-base-content/70">{terme}</dt>
      <dd className="whitespace-pre-line">{children}</dd>
    </div>
  )
}

export default function RevueDetailPage() {
  const { id } = useParams()
  const { donnees: analyse, erreur, reessayer, recharger } = useRessource(`/revue/analyses/${id}/`)
  const { donnees: classes } = useRessource('/classes/')

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!analyse) return <Attente />
  const { lesion } = analyse

  return (
    <>
      <EntetePage
        titre={analyse.patient}
        sousTitre={`${LOCALISATIONS[lesion.localisation]} · reçue le ${formaterDateHeure(analyse.cree_le)}`}
      >
        <div className="flex items-center gap-3">
          <span className="badge badge-outline badge-primary">{STATUTS[analyse.statut]}</span>
          {analyse.resultat && (
            <Link to={`/espace/revue/${id}/lab`} viewTransition className="btn btn-sm btn-primary btn-outline">
              Ouvrir le Lab IA
            </Link>
          )}
        </div>
      </EntetePage>

      <div className="grid gap-4 lg:grid-cols-3">
        <Panneau titre="Images">
          <div className="space-y-4">
            <Figure chemin={`/analyses/${id}/image/`} legende="Image soumise" />
            {analyse.a_carte && (
              <Figure chemin={`/revue/analyses/${id}/carte/`} legende="Zones qui ont pesé dans la prédiction" />
            )}
          </div>
        </Panneau>

        <div className="space-y-4 lg:col-span-2">
          <Panneau titre="Dossier">
            <dl className="grid gap-4 sm:grid-cols-3">
              <Info terme="Lésion">{LOCALISATIONS[lesion.localisation]}</Info>
              <Info terme="Apparue le">
                {lesion.date_apparition ? formaterDate(lesion.date_apparition) : 'Non renseigné'}
              </Info>
              <Info terme="Type d'image">{TYPES_IMAGE[analyse.type_image]}</Info>
              <Info terme="Description du patient" className="sm:col-span-3">
                {lesion.description || 'Aucune'}
              </Info>
            </dl>
          </Panneau>

          <div className="grid gap-4 md:grid-cols-2">
            <Panneau
              titre="Résultat du modèle"
              action={
                analyse.modele === 'simulation' && (
                  <span className="badge badge-warning badge-sm">Simulation, sans valeur médicale</span>
                )
              }
            >
              <p className="mb-3 text-sm">
                <PredictionCourte analyse={analyse} />
              </p>
              {analyse.resultat && <Probabilites probabilites={analyse.resultat.probabilites} />}
            </Panneau>
            <Panneau titre="Avis du praticien">
              {analyse.validation && <AvisPraticien validation={analyse.validation} />}
              {analyse.statut === 'analysee' && classes && (
                <FormulaireValidation analyse={analyse} classes={classes} onValide={recharger} />
              )}
              {analyse.statut === 'soumise' && (
                <p className="text-sm text-base-content/70">Le modèle n'a pas encore traité cette image.</p>
              )}
            </Panneau>
          </div>
          <Panneau titre="Échanges avec le patient" plein>
            <div className="p-3">
              <Conversation analyseId={analyse.id} />
            </div>
          </Panneau>
        </div>
      </div>
    </>
  )
}
