import { Link, useParams } from 'react-router'
import { pourcent } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import { Chevron } from '../../shared/ui/icones'
import Panneau from '../../shared/ui/Panneau'
import Tuile from '../../shared/ui/Tuile'
import ImageProtegee from '../analyses/ImageProtegee'
import { useRessource } from '../auth/useRessource'
import CarteInteractive from './CarteInteractive'
import ControleQualite from './ControleQualite'
import Histogramme from './Histogramme'
import Scores from './Scores'

const ETAPES = ['Contrôle qualité', 'Prétraitement', 'Inférence', 'Scores', 'Explication']

function Etape({ numero, titre, children, action, className = '' }) {
  return (
    <Panneau titre={`${numero}. ${titre}`} action={action} className={className}>
      {children}
    </Panneau>
  )
}

function Chaine() {
  return (
    <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-base-content/70">
      {ETAPES.map((etape, rang) => (
        <li key={etape} className="flex items-center gap-2">
          <span className="grid size-5 place-items-center rounded-full bg-primary text-[10px] font-semibold text-primary-content">
            {rang + 1}
          </span>
          {etape}
          {rang < ETAPES.length - 1 && <Chevron className="size-3 text-base-content/40" />}
        </li>
      ))}
    </ol>
  )
}

export default function LabPage() {
  const { id } = useParams()
  const { donnees: lab, erreur, reessayer } = useRessource(`/revue/analyses/${id}/lab/`)
  const { donnees: analyse } = useRessource(`/revue/analyses/${id}/`)

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!lab || !analyse) return <Attente />

  const { pretraitement: pre, inference, scores } = lab
  const version = inference.version
  const simule = inference.modele === 'simulation'
  const premier = scores[0]

  return (
    <>
      <EntetePage titre="AI Analysis Lab" sousTitre={`Ce que le modèle a vu et décidé · ${analyse.patient}`}>
        <Link to={`/espace/revue/${id}`} viewTransition className="btn btn-sm">
          Retour à l'analyse
        </Link>
      </EntetePage>

      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-box border border-base-300 bg-base-100 px-4 py-3">
          <Chaine />
          {simule && <span className="badge badge-warning badge-sm">Moteur simulé, sans valeur médicale</span>}
        </div>

        <div className="grid items-start gap-4 lg:grid-cols-2">
          <Etape numero={1} titre="Contrôle qualité (RM3)">
            <ControleQualite qualite={lab.qualite} />
          </Etape>
          <Etape numero={2} titre="Prétraitement">
            <div className="grid grid-cols-2 gap-4">
              <ImageProtegee chemin={`/analyses/${id}/image/`} legende={`Originale · ${pre.origine[0]} × ${pre.origine[1]}`} />
              <ImageProtegee
                chemin={`/revue/analyses/${id}/vue-modele/`}
                legende={`Vue du modèle · ${pre.taille} × ${pre.taille}`}
                rendu="net"
              />
            </div>
            <div className="mt-4">
              <Histogramme histogramme={pre.histogramme} />
            </div>
            <p className="mt-3 text-xs text-base-content/70">
              Redimensionnement à {pre.taille} × {pre.taille}, puis normalisation par canal : (pixel − moyenne) / écart,
              avec les valeurs d'ImageNet ({pre.moyenne.join(' · ')} / {pre.ecart.join(' · ')}).
            </p>
          </Etape>
        </div>

        <section>
          <h2 className="mb-2 text-sm font-semibold">3. Inférence</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Tuile
              libelle="Temps d'inférence"
              valeur={inference.duree_ms == null ? '–' : `${inference.duree_ms} ms`}
              detail={simule ? 'moteur simulé : aucun réseau exécuté' : 'aller-retour vers le service, réseau compris'}
            />
            <Tuile
              libelle="Modèle"
              valeur={<span className="text-xl">{inference.modele}</span>}
              detail={version ? `${version.architecture} · température ${version.temperature.toFixed(2)}` : 'version non importée'}
              lien={{ vers: '/espace/modeles', texte: 'Historique des modèles' }}
            />
            <Tuile
              libelle="Confiance"
              valeur={pourcent(premier.valeur)}
              jauge={premier.valeur}
              statut={{
                niveau: premier.valeur >= lab.seuil ? 'ok' : 'alerte',
                texte: premier.valeur >= lab.seuil ? `Au-dessus du seuil ${pourcent(lab.seuil)}` : 'Incertaine (RM2)',
              }}
            />
            <Tuile
              libelle="Doute du modèle"
              valeur={`marge ${pourcent(lab.marge)}`}
              detail={`Entropie ${pourcent(lab.entropie)} : 0 % = certain, 100 % = scores tous égaux`}
            />
          </div>
        </section>

        <div className="grid gap-4 lg:grid-cols-5">
          <Etape numero={4} titre="Scores des 7 classes" className="lg:col-span-3">
            <Scores scores={scores} seuil={lab.seuil} simule={simule} />
          </Etape>
          <Etape numero={5} titre="Explication (Grad-CAM)" className="lg:col-span-2">
            {lab.cartes_classes?.length > 0 ? (
              <CarteInteractive id={id} classes={lab.cartes_classes} scores={scores} />
            ) : lab.a_carte ? (
              <div className="grid grid-cols-2 gap-4">
                <ImageProtegee chemin={`/revue/analyses/${id}/vue-modele/`} legende="Image analysée" rendu="net" />
                <ImageProtegee chemin={`/revue/analyses/${id}/carte/`} legende={`Zones qui ont fait pencher vers « ${premier.libelle} »`} />
              </div>
            ) : (
              <div className="rounded-box border border-dashed border-base-300 p-6 text-center text-sm text-base-content/70">
                <p className="font-medium text-base-content">Pas de carte pour cette analyse</p>
                <p className="mt-1">
                  {simule
                    ? "Le moteur simulé ne regarde pas l'image : la carte d'attention apparaîtra avec le modèle entraîné."
                    : "Le service n'a pas renvoyé de carte pour cette image."}
                </p>
              </div>
            )}
            {lab.a_activations && (
              <div className="mt-4">
                <ImageProtegee chemin={`/revue/analyses/${id}/activations/`} legende="Activations : les 8 canaux les plus actifs de la dernière couche convolutive" rendu="net" carre={false} />
              </div>
            )}
          </Etape>
        </div>
      </div>
    </>
  )
}
