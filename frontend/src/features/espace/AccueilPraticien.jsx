import { useState } from 'react'
import { Link } from 'react-router'
import { ecart } from '../../shared/ecart'
import { formaterDate, formaterDateHeure, formaterDuree, ilYaTemps, pourcent } from '../../shared/format'
import { useIntervalle } from '../../shared/hooks/useMouvement'
import { useNouveaux } from '../../shared/hooks/useNouveaux'
import Attente from '../../shared/ui/Attente'
import Carrousel, { Annonce } from '../../shared/ui/Carrousel'
import EchecChargement from '../../shared/ui/EchecChargement'
import EnDirect from '../../shared/ui/EnDirect'
import EntetePage from '../../shared/ui/EntetePage'
import { Alerte, Bulle, Coche, Envoi, Horloge } from '../../shared/ui/icones'
import JaugeLentille from '../../shared/ui/JaugeLentille'
import Panneau from '../../shared/ui/Panneau'
import Tuile from '../../shared/ui/Tuile'
import { useRessource } from '../auth/useRessource'
import { useEvenements } from '../messagerie/contextes'
import { LOCALISATIONS } from '../lesions/localisations'
import AnneauDelai from '../revue/AnneauDelai'
import { delai } from '../revue/delai'
import PredictionCourte from '../revue/PredictionCourte'
import AFaire from './AFaire'

const FILE = '/revue/analyses/?statut=analysee'
const DELAI_MAX = 48 * 60
const OBJECTIF_JOUR = 10 // avis par jour
const EN_DIRECT = 30_000 // ms entre deux rafraîchissements

function MesAvis() {
  const { donnees } = useRessource('/revue/analyses/?avis_de=moi&ordering=-validation__valide_le')
  if (!donnees) return <p className="p-4 text-sm text-base-content/70">Chargement…</p>
  if (donnees.count === 0) return <p className="p-4 text-sm text-base-content/70">Aucun avis rendu pour le moment.</p>
  return (
    <ul className="divide-y divide-base-200">
      {donnees.results.slice(0, 6).map((analyse) => (
        <li key={analyse.id}>
          <Link to={`/espace/revue/${analyse.id}`} viewTransition className="block px-4 py-2.5 text-sm hover:bg-base-200">
            <span className="flex justify-between gap-3">
              <span className="font-medium">{analyse.validation.classe.libelle}</span>
              <span className="text-xs tabular-nums text-base-content/70">{formaterDate(analyse.validation.valide_le)}</span>
            </span>
            <span className="text-xs text-base-content/70">
              {analyse.patient}
              {analyse.validation.est_correction && ' · correction du modèle'}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  )
}

/** Score du modèle en anneau : le visuel des annonces, sans montrer l'image du patient. */
function AnneauScore({ score, couleur }) {
  return (
    <span style={{ '--jauge': couleur }} className="block">
      <JaugeLentille ratio={score} libelle={`Confiance du modèle : ${pourcent(score)}`} className="size-28">
        <span className="text-xl font-semibold">{pourcent(score)}</span>
        <span className="text-[10px] text-neutral-content/70">confiance</span>
      </JaugeLentille>
    </span>
  )
}

/** Ce qui demande l'attention du praticien, en diapositives : alertes, arrivées, retard. */
function annonces({ file, stats, maintenant, notifications }) {
  const analyses = file.results
  const lieu = (a) => LOCALISATIONS[a.lesion.localisation]
  const examiner = (a) => ({ vers: `/espace/revue/${a.id}`, texte: 'Examiner' })
  const diapos = analyses
    .filter((a) => a.resultat?.classe.est_maligne)
    .slice(0, 3)
    .map((a) => ({
      cle: `alerte-${a.id}`,
      titre: `Lésion suspecte : ${a.resultat.classe.libelle}`,
      contenu: (
        <Annonce
          Icone={Alerte}
          ton="danger"
          etiquette="Lésion potentiellement maligne"
          titre={`${a.resultat.classe.libelle} suspecté · ${a.patient}`}
          texte={`${lieu(a)} · reçue ${ilYaTemps(a.cree_le, maintenant)}. À examiner en priorité.`}
          action={examiner(a)}
          visuel={<AnneauScore score={a.resultat.score} couleur="var(--color-error)" />}
        />
      ),
    }))

  const recente = analyses.toSorted((a, b) => new Date(b.cree_le) - new Date(a.cree_le))[0]
  if (recente && !diapos.some((d) => d.cle === `alerte-${recente.id}`)) {
    diapos.push({
      cle: `arrivee-${recente.id}`,
      titre: 'Dernière arrivée',
      contenu: (
        <Annonce
          Icone={Envoi}
          etiquette={`Dernière arrivée · ${stats.nouvelles_24h} en 24 h`}
          titre={`${recente.patient} · ${lieu(recente)}`}
          texte={
            recente.resultat
              ? `Le modèle propose « ${recente.resultat.classe.libelle} »${recente.est_incertaine ? ', sans certitude' : ''}.`
              : 'En attente du modèle.'
          }
          action={examiner(recente)}
          visuel={recente.resultat && <AnneauScore score={recente.resultat.score} couleur="var(--color-accent)" />}
        />
      ),
    })
  }

  const ancienne = stats.plus_ancienne
  if (ancienne) {
    const { texte } = delai(ancienne.cree_le, maintenant)
    diapos.push({
      cle: `ancienne-${ancienne.id}`,
      titre: 'Plus ancienne attente',
      contenu: (
        <Annonce
          Icone={Horloge}
          ton="attention"
          etiquette="Plus ancienne attente"
          titre={`Reçue ${ilYaTemps(ancienne.cree_le, maintenant)} · ${texte.toLowerCase()}`}
          texte="L'objectif est un avis en moins de 48 h après la réception."
          action={{ vers: `/espace/revue/${ancienne.id}`, texte: "L'examiner" }}
        />
      ),
    })
  }

  const messages = notifications.filter((n) => n.sujet === 'message' && !n.lue)
  if (messages.length) {
    const dernier = messages[0]
    diapos.push({
      cle: `messages-${dernier.id}`,
      titre: 'Messages de patients',
      contenu: (
        <Annonce
          Icone={Bulle}
          etiquette={`Messages de patients · ${messages.length} non lu${messages.length > 1 ? 's' : ''}`}
          titre={dernier.titre}
          texte={`« ${dernier.texte} » · ${ilYaTemps(dernier.cree_le, maintenant)}`}
          action={{ vers: dernier.lien, texte: 'Répondre' }}
        />
      ),
    })
  }

  if (!diapos.length) {
    diapos.push({
      cle: 'vide',
      titre: 'File vide',
      contenu: (
        <Annonce
          Icone={Coche}
          ton="succes"
          etiquette="File de revue"
          titre="Aucune analyse n'attend votre avis"
          texte="Les nouvelles images apparaîtront ici dès leur analyse par le modèle."
        />
      ),
    })
  }
  const fait = stats.avis_aujourdhui
  diapos.push({
    cle: 'objectif',
    titre: 'Objectif du jour',
    contenu: (
      <Annonce
        Icone={Coche}
        ton="succes"
        etiquette="Objectif du jour"
        titre={
          fait >= OBJECTIF_JOUR
            ? `Objectif atteint : ${fait} avis rendus aujourd'hui`
            : `${fait} avis rendu${fait > 1 ? 's' : ''} sur ${OBJECTIF_JOUR} aujourd'hui`
        }
        texte={`${stats.avis_7j} avis cette semaine, dont ${stats.corrections_7j} correction${stats.corrections_7j > 1 ? 's' : ''} du modèle : chaque correction améliore le prochain entraînement.`}
        visuel={
          <span style={{ '--jauge': 'var(--color-accent)' }} className="block">
            <JaugeLentille ratio={Math.min(fait / OBJECTIF_JOUR, 1)} libelle={`${fait} avis sur ${OBJECTIF_JOUR}`} className="size-28">
              <span className="text-xl font-semibold">
                {fait}/{OBJECTIF_JOUR}
              </span>
              <span className="text-[10px] text-neutral-content/70">avis</span>
            </JaugeLentille>
          </span>
        }
      />
    ),
  })
  return diapos
}

export default function AccueilPraticien({ moi }) {
  const [maintenant, setMaintenant] = useState(Date.now)
  useIntervalle(() => setMaintenant(Date.now()), EN_DIRECT)
  const { donnees: file, erreur, reessayer } = useRessource(`${FILE}&ordering=-est_incertaine,cree_le`, {
    intervalle: EN_DIRECT,
  })
  const { donnees: stats, le } = useRessource('/revue/statistiques/', { intervalle: EN_DIRECT })
  const nouveaux = useNouveaux(file?.results.map((a) => a.id) ?? null)
  const { donnees: notifications, recharger } = useRessource('/notifications/', { intervalle: EN_DIRECT })
  // Un message de patient arrive ou est lu : la liste « À faire » suit sans attendre.
  useEvenements((evenement) => {
    if (evenement.type === 'notification' || evenement.type === 'notifications_lues') recharger()
  })

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!stats || !file) return <Attente />
  const plusAncienne = stats.plus_ancienne
  const attente = plusAncienne && Math.round((maintenant - new Date(plusAncienne.cree_le)) / 60000)
  const enRetard = attente > DELAI_MAX
  const s = (n) => (n > 1 ? 's' : '')

  return (
    <>
      <EntetePage titre={`Bonjour ${moi.first_name || moi.email}`} sousTitre="Espace praticien · revue des analyses">
        <EnDirect le={le} />
      </EntetePage>

      <div className="space-y-4">
        <Carrousel libelle="À la une" diapositives={annonces({ file, stats, maintenant, notifications: notifications?.results ?? [] })} />

        <div className="grid gap-4 lg:grid-cols-5">
          <section
            className="bandeau-argent apparait flex flex-col items-center gap-6 rounded-box p-6 text-neutral-content sm:flex-row lg:col-span-2"
            style={{ '--jauge': 'var(--color-warning)', '--rang': 1 }}
          >
            <JaugeLentille
              ratio={stats.attente ? stats.attente_incertaines / stats.attente : 0}
              libelle={`${stats.attente} analyses en attente, dont ${stats.attente_incertaines} incertaines`}
            >
              <span className="text-3xl font-semibold">{stats.attente}</span>
              <span className="text-xs text-neutral-content/70">en attente</span>
            </JaugeLentille>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-neutral-content/70">Votre file</p>
              <h2 className="mt-1 text-lg font-semibold leading-snug">
                {stats.attente
                  ? `${stats.attente} analyse${s(stats.attente)} attend${stats.attente > 1 ? 'ent' : ''} votre avis`
                  : 'Aucune analyse en attente'}
              </h2>
              <p className="mt-2 text-sm text-neutral-content/80">
                L'arc jaune montre les incertaines ({stats.attente_incertaines}) : le modèle doute, elles passent en premier.
              </p>
              <Link to="/espace/revue" viewTransition className="btn btn-sm mt-4 border-none bg-neutral-content text-neutral hover:bg-neutral-content/90">
                Ouvrir la file de revue
              </Link>
            </div>
          </section>
          <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:col-span-3">
            <Tuile
              rang={2}
              libelle="Nouvelles 24 h"
              valeur={stats.nouvelles_24h}
              tendance={stats.arrivees.map((j) => j.nombre)}
              detail="arrivées sur 14 jours"
              lien={{ vers: '/espace/revue', texte: 'Voir la file' }}
            />
            <Tuile
              rang={3}
              libelle="Plus ancienne attente"
              valeur={attente == null ? '–' : formaterDuree(attente)}
              statut={
                attente != null && {
                  niveau: enRetard ? 'alerte' : 'ok',
                  texte: enRetard ? 'Au-delà de 48 h' : 'Dans les 48 h',
                }
              }
              lien={plusAncienne && { vers: `/espace/revue/${plusAncienne.id}`, texte: "L'examiner" }}
            />
            <Tuile
              rang={4}
              libelle="Objectif du jour"
              valeur={`${stats.avis_aujourdhui} / ${OBJECTIF_JOUR}`}
              jauge={stats.avis_aujourdhui / OBJECTIF_JOUR}
              statut={stats.avis_aujourdhui >= OBJECTIF_JOUR && { niveau: 'ok', texte: 'Objectif atteint' }}
              detail="avis rendus aujourd'hui"
            />
            <Tuile
              rang={5}
              libelle="Mes avis · 7 jours"
              valeur={stats.avis_7j}
              comparaison={ecart(stats.avis_7j, stats.avis_7j_precedents, { suffixe: 'vs semaine précédente' })}
              detail={`${stats.corrections_7j} correction${s(stats.corrections_7j)} du modèle · ${stats.avis_total} au total`}
            />
          </div>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <Panneau titre="File de revue · incertaines d'abord" plein className="lg:col-span-2" rang={6}>
            {file.count === 0 && <p className="p-4 text-sm text-base-content/70">Aucune analyse n'attend votre avis.</p>}
            {file.count > 0 && (
              <table className="table table-sm">
                <thead>
                  <tr>
                    <th>Reçue le</th>
                    <th>Patient</th>
                    <th>Lésion</th>
                    <th>Modèle</th>
                    <th>Délai</th>
                    <th>
                      <span className="sr-only">Action</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {file.results.slice(0, 8).map((analyse) => (
                    <tr key={analyse.id} className={`hover:bg-base-200 ${nouveaux.has(analyse.id) ? 'nouveau' : ''}`}>
                      <td className="whitespace-nowrap tabular-nums">
                        {nouveaux.has(analyse.id) && (
                          <span className="badge badge-primary badge-xs mr-1.5 align-middle">nouveau</span>
                        )}
                        {formaterDateHeure(analyse.cree_le)}
                      </td>
                      <td>{analyse.patient}</td>
                      <td>{LOCALISATIONS[analyse.lesion.localisation]}</td>
                      <td>
                        <PredictionCourte analyse={analyse} />
                      </td>
                      <td>
                        <AnneauDelai creeLe={analyse.cree_le} maintenant={maintenant} />
                      </td>
                      <td className="text-right">
                        <Link to={`/espace/revue/${analyse.id}`} viewTransition className="btn btn-xs btn-primary btn-outline">
                          Examiner
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panneau>
          <div className="flex min-w-0 flex-col gap-4">
            <Panneau titre="À faire aujourd'hui" plein rang={7}>
              <AFaire analyses={file.results} notifications={notifications?.results ?? []} maintenant={maintenant} />
            </Panneau>
            <Panneau titre="Mes derniers avis" plein rang={8}>
              <MesAvis />
            </Panneau>
          </div>
        </div>
      </div>
    </>
  )
}
