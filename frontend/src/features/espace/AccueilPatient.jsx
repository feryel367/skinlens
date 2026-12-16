import { useState } from 'react'
import { Link } from 'react-router'
import { formaterDate, STATUTS, TYPES_IMAGE } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import Carrousel, { Annonce } from '../../shared/ui/Carrousel'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import { Appareil, Coche, Horloge } from '../../shared/ui/icones'
import JaugeLentille from '../../shared/ui/JaugeLentille'
import Panneau from '../../shared/ui/Panneau'
import Tuile from '../../shared/ui/Tuile'
import CarteAnalyse from '../analyses/CarteAnalyse'
import SuiviAnalyse from '../analyses/SuiviAnalyse'
import VignetteRonde from '../analyses/VignetteRonde'
import { useRessource } from '../auth/useRessource'
import CarteCorps from '../lesions/CarteCorps'
import { LOCALISATIONS } from '../lesions/localisations'

const RAPPEL_JOURS = 30
const JOUR_MS = 864e5

function resultat(analyse) {
  if (analyse.validation) return `${analyse.validation.classe.libelle} (praticien)`
  if (analyse.resultat) return `${analyse.resultat.classe.libelle} (modèle)`
  return analyse.statut === 'soumise' ? 'En attente du modèle' : 'En attente du praticien'
}

function DernieresAnalyses({ analyses }) {
  if (analyses.count === 0) return <p className="p-4 text-sm text-base-content/70">Aucune image envoyée.</p>
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th>Date</th>
          <th>Type</th>
          <th>Parcours</th>
          <th>Résultat</th>
        </tr>
      </thead>
      <tbody>
        {analyses.results.slice(0, 6).map((analyse) => (
          <tr key={analyse.id}>
            <td className="tabular-nums">{formaterDate(analyse.cree_le)}</td>
            <td>{TYPES_IMAGE[analyse.type_image]}</td>
            <td>
              <span className="flex items-center gap-3 text-primary">
                <SuiviAnalyse statut={analyse.statut} />
                <span className="text-xs text-base-content/70">{STATUTS[analyse.statut]}</span>
              </span>
            </td>
            <td>{resultat(analyse)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Les nouveautés du patient, en diapositives : avis reçus, analyse en cours, rappel, conseil. */
function annonces({ aLire, enRevue, lesions, analyses, maintenant }) {
  const lieu = Object.fromEntries(lesions.results.map((l) => [l.id, LOCALISATIONS[l.localisation]]))
  const diapos = aLire.results.slice(0, 3).map((analyse) => ({
    cle: `avis-${analyse.id}`,
    titre: 'Nouvel avis du praticien',
    contenu: (
      <Annonce
        Icone={Coche}
        ton="succes"
        etiquette="Nouvel avis du praticien"
        titre={analyse.validation.classe.libelle}
        texte={`${lieu[analyse.lesion] ?? 'Lésion'} · image du ${formaterDate(analyse.cree_le)}. Lisez l'avis complet et téléchargez le compte rendu.`}
        action={{
          vers: `/espace/lesions/${analyse.lesion}`,
          texte: "Lire l'avis",
        }}
        visuel={<VignetteRonde chemin={`/analyses/${analyse.id}/image/`} alt="Lésion photographiée" />}
      />
    ),
  }))

  const enCours = enRevue.results[0]
  if (enCours) {
    diapos.push({
      cle: `revue-${enCours.id}`,
      titre: 'Analyse en cours de revue',
      contenu: (
        <Annonce
          Icone={Horloge}
          ton="attention"
          etiquette={`En cours de revue${enRevue.count > 1 ? ` · ${enRevue.count} images` : ''}`}
          titre="Un praticien va examiner votre image"
          texte={`${lieu[enCours.lesion] ?? 'Lésion'} · envoyée le ${formaterDate(enCours.cree_le)}. L'IA l'a analysée ; l'avis du praticien compte plus que le sien.`}
          visuel={
            <span className="block text-[oklch(86%_0.12_80)]">
              <SuiviAnalyse statut={enCours.statut} grand />
            </span>
          }
        />
      ),
    })
  }

  // Analyses de la plus récente à la plus ancienne : la première par lésion est la dernière.
  const derniere = {}
  for (const a of analyses.results) derniere[a.lesion] ??= new Date(a.cree_le)
  const oubliee = lesions.results
    .map((l) => ({
      ...l,
      jours: derniere[l.id] && Math.floor((maintenant - derniere[l.id]) / JOUR_MS),
    }))
    .filter((l) => l.jours >= RAPPEL_JOURS)
    .sort((a, b) => b.jours - a.jours)[0]
  if (oubliee) {
    diapos.push({
      cle: `rappel-${oubliee.id}`,
      titre: 'Rappel de suivi',
      contenu: (
        <Annonce
          Icone={Appareil}
          etiquette="Rappel de suivi"
          titre={`${LOCALISATIONS[oubliee.localisation]} : pas de nouvelle photo depuis ${oubliee.jours} jours`}
          texte="Une photo par mois permet au praticien de voir si la lésion change."
          action={{
            vers: `/espace/lesions/${oubliee.id}/analyses/nouvelle`,
            texte: 'Prendre une photo',
          }}
        />
      ),
    })
  }

  if (analyses.count === 0) {
    diapos.unshift({
      cle: 'bienvenue',
      titre: 'Bienvenue',
      contenu: (
        <Annonce
          Icone={Appareil}
          etiquette="Bienvenue sur SkinLens"
          titre="Photographiez une lésion pour commencer"
          texte="Décrivez la lésion, envoyez une photo : l'IA l'analyse en quelques secondes, puis un praticien donne son avis."
          action={{ vers: '/espace/lesions/nouvelle', texte: 'Décrire ma première lésion' }}
        />
      ),
    })
  }

  diapos.push({
    cle: 'conseil',
    titre: 'Conseil photo',
    contenu: (
      <Annonce
        Icone={Appareil}
        etiquette="Conseil"
        titre="Une photo nette, bien éclairée, la lésion au centre"
        texte="Lumière du jour, sans flash, à 10 ou 15 cm. Si l'image est floue ou trop sombre, SkinLens vous le dit tout de suite."
      />
    ),
  })
  return diapos
}

export default function AccueilPatient({ moi }) {
  const [maintenant] = useState(Date.now)
  const { donnees: aLire, erreur, reessayer, recharger } = useRessource('/analyses/?statut=validee')
  const { donnees: lesions } = useRessource('/lesions/')
  const { donnees: analyses } = useRessource('/analyses/')
  const { donnees: enRevue } = useRessource('/analyses/?statut=analysee')
  const { donnees: cloturees, recharger: rechargerCloturees } = useRessource('/analyses/?statut=cloturee')

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!aLire || !lesions || !analyses || !enRevue || !cloturees) return <Attente />
  const total = analyses.count
  const revues = aLire.count + cloturees.count
  const apresLecture = () => {
    recharger()
    rechargerCloturees()
  }

  return (
    <>
      <EntetePage titre={`Bonjour ${moi.first_name || moi.email}`} sousTitre="Suivi de vos lésions cutanées">
        <Link to="/espace/lesions/nouvelle" viewTransition className="btn btn-primary btn-sm">
          Nouvelle lésion
        </Link>
      </EntetePage>

      <div className="space-y-4">
        <Carrousel
          libelle="À la une"
          diapositives={annonces({
            aLire,
            enRevue,
            lesions,
            analyses,
            maintenant,
          })}
        />

        <div className="grid gap-4 lg:grid-cols-5">
          <section
            className="bandeau-argent apparait flex flex-col items-center gap-6 rounded-box p-6 text-neutral-content sm:flex-row lg:col-span-2"
            style={{ '--jauge': 'var(--color-accent)', '--rang': 1 }}
          >
            <JaugeLentille
              ratio={total ? revues / total : 0}
              libelle={`${revues} images sur ${total} revues par un praticien`}
            >
              <span className="text-3xl font-semibold">
                {revues}
                <span className="text-lg text-neutral-content/60">/{total}</span>
              </span>
              <span className="text-xs text-neutral-content/70">revues</span>
            </JaugeLentille>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-neutral-content/70">Votre suivi</p>
              <h2 className="mt-1 text-lg font-semibold leading-snug">
                {total
                  ? `${revues} de vos ${total} images ont reçu l'avis d'un praticien`
                  : 'Envoyez une première image'}
              </h2>
              <p className="mt-2 text-sm text-neutral-content/80">
                Chaque image est examinée par un praticien : son avis compte plus que celui du modèle.
              </p>
            </div>
          </section>
          <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:col-span-3">
            <Tuile
              rang={2}
              libelle="Résultats à lire"
              valeur={aLire.count}
              statut={
                aLire.count > 0 && {
                  niveau: 'ok',
                  texte: 'Nouvel avis disponible',
                }
              }
              detail={aLire.count ? 'ci-dessous' : 'rien de nouveau'}
            />
            <Tuile
              rang={3}
              libelle="En cours de revue"
              valeur={enRevue.count}
              detail="un praticien va les examiner"
              lien={{ vers: '/espace/historique', texte: 'Historique' }}
            />
            <Tuile
              rang={4}
              libelle="Lésions suivies"
              valeur={lesions.count}
              lien={{ vers: '/espace/lesions', texte: 'Mes lésions' }}
            />
            <Tuile
              rang={5}
              libelle="Images envoyées"
              valeur={total}
              lien={{ vers: '/espace/historique', texte: 'Tout voir' }}
            />
          </div>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="min-w-0 space-y-4 lg:col-span-2">
            <Panneau titre="Résultats à lire" rang={6}>
              {aLire.count === 0 && (
                <p className="text-sm text-base-content/70">
                  Aucun nouvel avis. Vous le verrez ici dès qu'un praticien aura revu une de vos images.
                </p>
              )}
              {aLire.count > 0 && (
                <ul className="-my-4 divide-y divide-base-200">
                  {aLire.results.map((analyse) => (
                    <CarteAnalyse key={analyse.id} analyse={analyse} onChange={apresLecture} avecLienLesion />
                  ))}
                </ul>
              )}
            </Panneau>
            <Panneau
              titre="Dernières analyses"
              plein
              rang={8}
              action={
                <Link to="/espace/historique" viewTransition className="link text-sm">
                  Historique complet
                </Link>
              }
            >
              <DernieresAnalyses analyses={analyses} />
            </Panneau>
          </div>
          <Panneau
            titre="Mes lésions sur le corps"
            plein
            rang={7}
            className="self-start"
            action={
              <Link to="/espace/lesions" viewTransition className="link text-sm">
                Tout voir
              </Link>
            }
          >
            {lesions.count === 0 && <p className="p-4 text-sm text-base-content/70">Aucune lésion enregistrée.</p>}
            {lesions.count > 0 && (
              <div className="border-b border-base-200 p-4">
                <CarteCorps lesions={lesions.results} aLire={new Set(aLire.results.map((a) => a.lesion))} />
              </div>
            )}
            <ul className="divide-y divide-base-200">
              {lesions.results.slice(0, 6).map((lesion) => (
                <li key={lesion.id}>
                  <Link
                    to={`/espace/lesions/${lesion.id}`}
                    viewTransition
                    className="flex justify-between gap-3 px-4 py-2.5 text-sm hover:bg-base-200"
                  >
                    <span>{LOCALISATIONS[lesion.localisation]}</span>
                    <span className="text-base-content/70">
                      {lesion.nombre_analyses} image
                      {lesion.nombre_analyses > 1 && 's'}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </Panneau>
        </div>

        <p className="text-xs text-base-content/70">
          SkinLens est une aide au triage : ses résultats ne constituent pas un diagnostic et ne remplacent pas un
          médecin.
        </p>
      </div>
    </>
  )
}
