import { useState } from 'react'
import { Link } from 'react-router'
import { ecart } from '../../shared/ecart'
import { formaterDate, formaterDuree, ilYa, ilYaTemps, pourcent, TYPES_IMAGE } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import Carrousel, { Annonce } from '../../shared/ui/Carrousel'
import EchecChargement from '../../shared/ui/EchecChargement'
import EnDirect from '../../shared/ui/EnDirect'
import EntetePage from '../../shared/ui/EntetePage'
import { Alerte, Envoi, Livre, Puce } from '../../shared/ui/icones'
import JaugeLentille from '../../shared/ui/JaugeLentille'
import Panneau from '../../shared/ui/Panneau'
import Segments from '../../shared/ui/Segments'
import Tuile from '../../shared/ui/Tuile'
import { useRessource } from '../auth/useRessource'
import Activite from './Activite'
import ActiviteRecente from './ActiviteRecente'
import { joursContinus } from './jours'
import MatriceConfusion from './MatriceConfusion'
import { mesuresEnService } from './mesures'
import ModeleEnService from './ModeleEnService'
import Parcours from './Parcours'
import Repartition from './Repartition'
import SimulateurSeuil from './SimulateurSeuil'

const PERIODES = [
  ['7', '7 jours'],
  ['30', '30 jours'],
  ['90', '90 jours'],
  ['', 'Tout'],
]
const DELAI_MAX = 48 * 60 // minutes : au-delà, une analyse attend trop
const OBJECTIF_AVIS = 24 * 60
const EN_DIRECT = 60_000 // ms entre deux rafraîchissements

const part = (n, total) => (total ? Math.round((n / total) * 100) : null)

function Choix({ libelle, valeur, onChange, options }) {
  return (
    <select
      aria-label={libelle}
      value={valeur}
      onChange={(e) => onChange(e.target.value)}
      className="select select-sm w-auto"
    >
      {options.map(([cle, texte]) => (
        <option key={cle} value={cle}>
          {texte}
        </option>
      ))}
    </select>
  )
}

/** Le chiffre qui résume la qualité du modèle, sur la lentille de SkinLens. */
function Bandeau({ stats }) {
  const accord = stats.validees ? stats.accords / stats.validees : null
  const avant = stats.precedent
  const comparaison = ecart(part(stats.accords, stats.validees), avant && part(avant.accords, avant.validees), {
    hausseFavorable: true,
    unite: ' pts',
  })
  return (
    <section
      className="bandeau-argent apparait flex flex-col items-center gap-6 rounded-box p-6 text-neutral-content sm:flex-row lg:col-span-2"
      style={{ '--jauge': 'var(--color-accent)', '--rang': 1 }}
    >
      <JaugeLentille ratio={accord} libelle={`Accord modèle et praticiens : ${accord == null ? 'aucun avis' : pourcent(accord)}`}>
        <span className="text-3xl font-semibold">{accord == null ? '–' : pourcent(accord)}</span>
        <span className="text-xs text-neutral-content/70">d'accord</span>
      </JaugeLentille>
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-neutral-content/70">Qualité du modèle</p>
        <h2 className="mt-1 text-lg font-semibold leading-snug">Le modèle face aux praticiens</h2>
        <p className="mt-2 text-sm text-neutral-content/80">
          {stats.validees
            ? `Sur ${stats.validees} avis rendus, ${stats.accords} confirment la prédiction et ${stats.validees - stats.accords} la corrigent.`
            : "Aucun avis de praticien sur cette période : l'accord se mesurera dès les premières validations."}
        </p>
        {comparaison && <p className="mt-2 text-xs tabular-nums text-neutral-content/70">{comparaison.texte}</p>}
      </div>
    </section>
  )
}

const s = (n) => (n > 1 ? 's' : '')

/** Les nouvelles de la plateforme, en diapositives : modèle en service, retards, activité, journal. */
function annonces({ stats, versions, journal, attente, enRetard, maintenant }) {
  const diapos = []
  const enService = mesuresEnService(versions)
  if (enService) {
    const { active, mesures } = enService
    diapos.push({
      cle: `modele-${active.version}`,
      titre: 'Modèle en service',
      contenu: (
        <Annonce
          Icone={Puce}
          etiquette="Modèle en service"
          titre={`${active.version} analyse les nouvelles images`}
          texte={
            mesures
              ? `AUC ${pourcent(mesures.auc_macro)} · sensibilité au mélanome ${pourcent(mesures.melanome?.sensibilite ?? 0)} sur ${mesures.images} images de test · importé le ${formaterDate(active.importe_le)}.`
              : `Importé le ${formaterDate(active.importe_le)}.`
          }
          action={{ vers: '/espace/modeles', texte: 'Voir les versions' }}
          visuel={
            mesures && (
              <span style={{ '--jauge': 'var(--color-accent)' }} className="block">
                <JaugeLentille ratio={mesures.auc_macro} libelle={`AUC ${pourcent(mesures.auc_macro)}`} className="size-28">
                  <span className="text-xl font-semibold">{pourcent(mesures.auc_macro)}</span>
                  <span className="text-[10px] text-neutral-content/70">AUC</span>
                </JaugeLentille>
              </span>
            )
          }
        />
      ),
    })
  }
  if (enRetard) {
    diapos.push({
      cle: 'retard',
      titre: 'Analyses hors délai',
      contenu: (
        <Annonce
          Icone={Alerte}
          ton="danger"
          etiquette="Analyses hors délai"
          titre={`La plus ancienne attend un avis depuis ${formaterDuree(attente)}`}
          texte={`${stats.par_statut.analysee} analyse${s(stats.par_statut.analysee)} en attente, dont ${stats.attente_incertaines} incertaine${s(stats.attente_incertaines)}. L'objectif est un avis en moins de 48 h.`}
        />
      ),
    })
  }
  diapos.push({
    cle: 'activite',
    titre: 'Activité de la période',
    contenu: (
      <Annonce
        Icone={Envoi}
        ton="succes"
        etiquette="Activité de la période"
        titre={`${stats.total} analyse${s(stats.total)} reçue${s(stats.total)}, ${stats.validees} avis rendu${s(stats.validees)}`}
        texte={
          stats.validees
            ? `Les praticiens confirment le modèle dans ${pourcent(stats.accords / stats.validees)} des cas.`
            : "Pas encore d'avis de praticien sur cette période."
        }
      />
    ),
  })
  const derniere = journal?.results[0]
  if (derniere) {
    diapos.push({
      cle: `journal-${derniere.id}`,
      titre: 'Dernière action tracée',
      contenu: (
        <Annonce
          Icone={Livre}
          etiquette="Journal d'audit"
          titre={`${derniere.action} · ${derniere.utilisateur}`}
          texte={`${ilYaTemps(derniere.le, maintenant)}. Chaque accès à une image médicale est tracé (RM5).`}
          action={{ vers: '/espace/journal', texte: 'Ouvrir le journal' }}
        />
      ),
    })
  }
  return diapos
}

export default function TableauDeBordPage() {
  const [periode, setPeriode] = useState('30')
  const [typeImage, setTypeImage] = useState('')
  const [maintenant] = useState(Date.now)
  const { donnees: versions } = useRessource('/modeles/')
  const { donnees: journal } = useRessource('/journal/', { intervalle: EN_DIRECT })
  const du = periode && ilYa(Number(periode) - 1)
  const requete = new URLSearchParams(Object.entries({ du, type_image: typeImage }).filter(([, v]) => v))
  const { donnees: stats, erreur, reessayer, le } = useRessource(`/statistiques/?${requete}`, { intervalle: EN_DIRECT })

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!stats) return <Attente />

  const avant = stats.precedent
  const attente = stats.attente_depuis && Math.round((maintenant - new Date(stats.attente_depuis)) / 60000)
  const enRetard = attente > DELAI_MAX
  const jours = joursContinus(stats.par_jour, du)

  return (
    <>
      <EntetePage titre="Tableau de bord" sousTitre="Activité de la plateforme et qualité du modèle">
        <div className="flex flex-wrap items-center gap-3">
          <EnDirect le={le} />
          <Segments libelle="Période" valeur={periode} onChange={setPeriode} options={PERIODES} />
          <Choix
            libelle="Type d'image"
            valeur={typeImage}
            onChange={setTypeImage}
            options={[['', "Tous les types d'image"], ...Object.entries(TYPES_IMAGE)]}
          />
        </div>
      </EntetePage>

      <div className="space-y-4">
        <Carrousel
          libelle="À la une"
          diapositives={annonces({ stats, versions, journal, attente, enRetard, maintenant })}
        />

        <div className="grid gap-4 lg:grid-cols-5">
          <Bandeau stats={stats} />
          <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:col-span-3">
            <Tuile
              rang={2}
              libelle="Analyses reçues"
              valeur={stats.total}
              comparaison={ecart(stats.total, avant?.total)}
              tendance={jours.map((j) => j.recues)}
            />
            <Tuile
              rang={3}
              libelle="En attente d'avis"
              valeur={stats.par_statut.analysee}
              detail={`dont ${stats.attente_incertaines} incertaine${stats.attente_incertaines > 1 ? 's' : ''}`}
              statut={
                attente != null && {
                  niveau: enRetard ? 'alerte' : 'ok',
                  texte: `Plus ancienne : ${formaterDuree(attente)}${enRetard ? ', hors délai' : ''}`,
                }
              }
            />
            <Tuile
              rang={4}
              libelle="Taux incertain"
              valeur={stats.total ? pourcent(stats.incertaines / stats.total) : '–'}
              jauge={stats.total ? stats.incertaines / stats.total : null}
              comparaison={ecart(part(stats.incertaines, stats.total), avant && part(avant.incertaines, avant.total), {
                hausseFavorable: false,
                unite: ' pts',
              })}
              detail="sous le seuil de confiance du modèle"
            />
            <Tuile
              rang={5}
              libelle="Délai d'avis moyen"
              valeur={stats.delai_minutes == null ? '–' : formaterDuree(stats.delai_minutes)}
              comparaison={ecart(
                stats.delai_minutes && Math.round(stats.delai_minutes / 60),
                avant?.delai_minutes && Math.round(avant.delai_minutes / 60),
                { hausseFavorable: false, unite: ' h' },
              )}
              statut={
                stats.delai_minutes != null && {
                  niveau: stats.delai_minutes <= OBJECTIF_AVIS ? 'ok' : 'alerte',
                  texte: stats.delai_minutes <= OBJECTIF_AVIS ? 'Objectif < 24 h tenu' : 'Objectif < 24 h dépassé',
                }
              }
            />
          </div>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <section className="apparait flex flex-col lg:col-span-2" style={{ '--rang': 6 }}>
            <h2 className="mb-2 text-sm font-semibold">Parcours des analyses</h2>
            <div className="flex-1 *:h-full">
              <Parcours parStatut={stats.par_statut} goulot={enRetard ? 'analysee' : null} />
            </div>
          </section>
          <Panneau titre="Modèle en service" rang={7}>
            {versions ? <ModeleEnService versions={versions} /> : <p className="text-sm text-base-content/70">Chargement…</p>}
          </Panneau>
        </div>

        <Panneau titre="Simulateur de seuil de confiance" rang={8}>
          {versions ? (
            <SimulateurSeuil test={versions.find((v) => v.active)?.metriques?.test} seuilEnService={stats.seuil_confiance} />
          ) : (
            <p className="text-sm text-base-content/70">Chargement…</p>
          )}
        </Panneau>

        <div className="grid gap-4 lg:grid-cols-3">
          <Panneau titre="Activité quotidienne" className="lg:col-span-2" rang={8}>
            <Activite parJour={stats.par_jour} debut={du} />
          </Panneau>
          <Panneau
            titre="Activité récente"
            plein
            rang={9}
            action={
              <Link to="/espace/journal" viewTransition className="link text-sm">
                Journal
              </Link>
            }
          >
            <ActiviteRecente />
          </Panneau>
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <Panneau titre="Diagnostics retenus par les praticiens" plein rang={10}>
            <Repartition
              entete="Classe"
              lignes={[...stats.par_classe]
                .sort((a, b) => b.nombre - a.nombre)
                .map((c) => ({ libelle: c.libelle, valeur: c.nombre, note: c.est_maligne && 'maligne' }))}
            />
          </Panneau>
          <Panneau titre="Matrice de confusion : praticien × modèle" rang={11}>
            <MatriceConfusion classes={stats.classes} matrice={stats.matrice} />
          </Panneau>
        </div>
      </div>
    </>
  )
}
