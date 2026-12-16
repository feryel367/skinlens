import { useState } from 'react'
import { useOutletContext } from 'react-router'
import { formaterDate, pourcent } from '../../shared/format'
import { useAction } from '../../shared/hooks/useAction'
import Attente from '../../shared/ui/Attente'
import BoutonConfirmation from '../../shared/ui/BoutonConfirmation'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import { Coche } from '../../shared/ui/icones'
import Panneau from '../../shared/ui/Panneau'
import { useApi } from '../auth/useApi'
import { useRessource } from '../auth/useRessource'
import MatriceConfusion from '../tableau/MatriceConfusion'
import Courbes from './Courbes'

const DOMAINES = [
  ['dermoscopique', 'Dermoscopie (HAM10000)'],
  ['smartphone', 'Smartphone (PAD-UFES-20)'],
]

// Pour chaque colonne : où lire la valeur, comment l'afficher, et si plus grand est meilleur.
const COLONNES = [
  ['Accuracy', (m, d) => m.test[d]?.accuracy, pourcent, true],
  ['Balanced acc.', (m, d) => m.test[d]?.balanced_accuracy, pourcent, true],
  ['F1 macro', (m, d) => m.test[d]?.f1_macro, pourcent, true],
  ['AUC macro', (m, d) => m.test[d]?.auc_macro, pourcent, true],
  ['Sensib. mélanome', (m, d) => m.test[d]?.melanome?.sensibilite, pourcent, true],
  ['ECE', (m, d) => m.test[d]?.ece, (v) => v.toFixed(3), false],
  ['Latence CPU', (m) => m.latence_ms_cpu, (v) => `${v} ms`, false],
  ['Taille', (m) => m.taille_mo, (v) => `${v} Mo`, false],
]

function meilleur(versions, lire, domaine, plusGrand) {
  const valeurs = versions.map((v) => lire(v.metriques, domaine)).filter((v) => v != null)
  if (valeurs.length < 2) return null
  return plusGrand ? Math.max(...valeurs) : Math.min(...valeurs)
}

function Vide() {
  return (
    <Panneau titre="Aucun modèle importé">
      <ol className="list-decimal space-y-1.5 pl-5 text-sm">
        <li>
          Entraîner sur Kaggle : <code>python entrainer.py … --architecture efficientnet_b0 | resnet50 | mobilenet_v3</code>
        </li>
        <li>
          Récupérer <code>modele.onnx</code>, <code>meta.json</code> et <code>rapport.json</code>.
        </li>
        <li>
          Importer : <code>python manage.py importer_modele chemin/vers/artefacts</code>
        </li>
      </ol>
      <p className="mt-3 text-xs text-base-content/70">
        Les métriques affichées ici viennent uniquement des rapports d'évaluation : aucune n'est saisie à la main.
      </p>
    </Panneau>
  )
}

function ParClasse({ mesures, classes }) {
  const libelle = Object.fromEntries(classes.map((c) => [c.code, c.libelle]))
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th>Classe</th>
          <th className="text-right">Précision</th>
          <th className="text-right">Rappel</th>
          <th className="text-right">F1</th>
        </tr>
      </thead>
      <tbody>
        {/* PostgreSQL (JSONB) ne garde pas l'ordre des clés : on retrie par code. */}
        {Object.keys(mesures.rappel_par_classe).sort().map((code) => (
          <tr key={code}>
            <td>{libelle[code] ?? code}</td>
            <td className="text-right tabular-nums">{pourcent(mesures.precision_par_classe?.[code] ?? 0)}</td>
            <td className="text-right tabular-nums">{pourcent(mesures.rappel_par_classe[code])}</td>
            <td className="text-right tabular-nums">{pourcent(mesures.f1_par_classe?.[code] ?? 0)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function ParSeuil({ parSeuil }) {
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th>Seuil de confiance</th>
          <th className="text-right">Images gardées</th>
          <th className="text-right">Justesse sur ces images</th>
        </tr>
      </thead>
      <tbody>
        {Object.entries(parSeuil)
          .sort(([a], [b]) => a - b)
          .map(([seuil, { couverture, justesse }]) => (
          <tr key={seuil}>
            <td className="tabular-nums">{pourcent(Number(seuil))}</td>
            <td className="text-right tabular-nums">{pourcent(couverture)}</td>
            <td className="text-right tabular-nums">{justesse == null ? '–' : pourcent(justesse)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

// Ce que la TTA et le seuil mélanome changent, mesuré sur le même jeu de test.
const GAINS = [
  ['Balanced accuracy', (m) => m.balanced_accuracy, true],
  ['F1 macro', (m) => m.f1_macro, true],
  ['AUC macro', (m) => m.auc_macro, true],
  ['Sensibilité mélanome', (m) => m.melanome?.sensibilite, true],
  ['Spécificité mélanome', (m) => m.melanome?.specificite, true],
  ['ECE (calibration)', (m) => m.ece, false],
]

function Ameliorations({ metriques, domaine }) {
  const reference = metriques.test_reference[domaine]
  const finale = metriques.test[domaine]
  return (
    <>
      <p className="px-4 pt-3 text-sm">
        TTA : <strong>{metriques.tta ? '8 vues moyennées' : 'non'}</strong> · Seuil mélanome :{' '}
        <strong>{metriques.seuil_melanome == null ? 'aucun (classe la plus probable)' : pourcent(metriques.seuil_melanome)}</strong>
      </p>
      <table className="table table-sm">
        <thead>
          <tr>
            <th>Mesure</th>
            <th className="text-right">Référence</th>
            <th className="text-right">Finale</th>
            <th className="text-right">Écart</th>
          </tr>
        </thead>
        <tbody>
          {GAINS.map(([titre, lire, plusGrand]) => {
            const [avant, apres] = [lire(reference), lire(finale)]
            const ecart = avant == null || apres == null ? null : apres - avant
            const mieux = ecart != null && ecart !== 0 && ecart > 0 === plusGrand
            const format = titre.startsWith('ECE') ? (v) => v.toFixed(3) : pourcent
            return (
              <tr key={titre}>
                <td>{titre}</td>
                <td className="text-right tabular-nums">{avant == null ? '–' : format(avant)}</td>
                <td className="text-right tabular-nums">{apres == null ? '–' : format(apres)}</td>
                <td className={`text-right tabular-nums ${mieux ? 'font-semibold text-primary' : ''}`}>
                  {ecart == null ? '–' : `${ecart > 0 ? '+' : ''}${titre.startsWith('ECE') ? ecart.toFixed(3) : `${(ecart * 100).toFixed(1)} pt`}`}
                  {mieux && <span className="sr-only"> (amélioration)</span>}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="px-4 py-2 text-xs text-base-content/70">
        Référence : une seule vue, classe la plus probable (comportement de la version 1). Finale : moyenne des 8 vues
        (4 quarts de tour, avec et sans miroir) et « mélanome » retenu dès son seuil, choisi sur la validation pour une
        sensibilité de 85 %.
      </p>
    </>
  )
}

/** B11 : une seule version en service ; l'admin peut en activer une autre. */
function EtatVersion({ version, estAdmin, onChange }) {
  const appeler = useApi()
  const activation = useAction(async () => {
    await appeler(`/modeles/${encodeURIComponent(version.version)}/activer/`, { methode: 'POST' })
    onChange()
  })
  if (version.active) {
    return (
      <span className="flex items-center gap-1 text-xs font-medium text-success">
        <Coche className="size-3.5" /> En service
      </span>
    )
  }
  if (!estAdmin) return null
  return (
    <BoutonConfirmation
      libelle="Mettre en service"
      question={`Les prochaines analyses seront faites par ${version.version}. Continuer ?`}
      onConfirmer={activation.executer}
      disabled={activation.enCours}
      className="btn btn-xs btn-outline btn-primary"
    />
  )
}

export default function ModelesPage() {
  const moi = useOutletContext()
  const { donnees: versions, erreur, reessayer, recharger } = useRessource('/modeles/')
  const { donnees: classes } = useRessource('/classes/')
  const [domaine, setDomaine] = useState('dermoscopique')
  const [choisie, setChoisie] = useState(null)

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!versions || !classes) return <Attente />
  // Le rapport range les classes dans l'ordre de ml/donnees.py (codes triés), pas par libellé.
  const parCode = [...classes].sort((a, b) => a.code.localeCompare(b.code))

  const detail = versions.find((v) => v.version === choisie) ?? versions[0]
  const mesures = detail?.metriques.test[domaine]

  return (
    <>
      <EntetePage titre="Évaluation des modèles" sousTitre="Versions entraînées, comparées sur le même jeu de test">
        <div role="tablist" className="join">
          {DOMAINES.map(([cle, libelle]) => (
            <button
              key={cle}
              role="tab"
              aria-selected={domaine === cle}
              onClick={() => setDomaine(cle)}
              className={`btn btn-sm join-item ${domaine === cle ? 'btn-primary' : ''}`}
            >
              {libelle}
            </button>
          ))}
        </div>
      </EntetePage>

      {versions.length === 0 ? (
        <Vide />
      ) : (
        <div className="space-y-4">
          <Panneau titre="Comparaison des versions" plein>
            <table className="table table-sm">
              <thead>
                <tr>
                  <th>Version</th>
                  <th>Architecture</th>
                  {COLONNES.map(([titre]) => (
                    <th key={titre} className="text-right">
                      {titre}
                    </th>
                  ))}
                  <th className="text-right">Analyses</th>
                  <th>État</th>
                </tr>
              </thead>
              <tbody>
                {versions.map((v) => (
                  <tr
                    key={v.version}
                    onClick={() => setChoisie(v.version)}
                    className={`cursor-pointer hover:bg-base-200 ${v === detail ? 'bg-primary/5' : ''}`}
                  >
                    <td>
                      <button className="font-medium" onClick={() => setChoisie(v.version)}>
                        {v.version}
                      </button>
                      <span className="block text-xs text-base-content/70">
                        {formaterDate(v.importe_le)}
                        {v.notes && ` · ${v.notes}`}
                      </span>
                    </td>
                    <td>{v.architecture}</td>
                    {COLONNES.map(([titre, lire, afficher, plusGrand]) => {
                      const valeur = lire(v.metriques, domaine)
                      const top = valeur != null && valeur === meilleur(versions, lire, domaine, plusGrand)
                      return (
                        <td key={titre} className={`text-right tabular-nums ${top ? 'font-semibold text-primary' : ''}`}>
                          {valeur == null ? '–' : afficher(valeur)}
                          {top && <span className="sr-only"> (meilleure valeur)</span>}
                        </td>
                      )
                    })}
                    <td className="text-right tabular-nums">{v.analyses}</td>
                    <td onClick={(evenement) => evenement.stopPropagation()}>
                      <EtatVersion version={v} estAdmin={moi.role === 'admin'} onChange={recharger} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="px-4 py-2 text-xs text-base-content/70">
              En bleu gras : meilleure valeur de la colonne. ECE, latence et taille : plus petit est meilleur.
            </p>
          </Panneau>

          {mesures ? (
            <div className="grid gap-4 lg:grid-cols-2">
              <Panneau titre={`${detail.version} · métriques par classe`} plein>
                <ParClasse mesures={mesures} classes={classes} />
              </Panneau>
              <Panneau titre="Matrice de confusion (jeu de test)">
                <MatriceConfusion
                  classes={parCode}
                  matrice={mesures.matrice_confusion}
                  legende="Lignes : vraie classe. Colonnes : classe prédite. La diagonale compte les bonnes réponses."
                  vide="Aucune image de test pour ce domaine."
                />
              </Panneau>
              {detail.metriques.test_reference?.[domaine] && (
                <Panneau titre="Ce que rapportent la TTA et le seuil mélanome" plein className="lg:col-span-2">
                  <Ameliorations metriques={detail.metriques} domaine={domaine} />
                </Panneau>
              )}
              {detail.metriques.historique?.length > 1 && (
                <Panneau titre={`${detail.version} · courbes d'apprentissage`} className="lg:col-span-2">
                  <Courbes historique={detail.metriques.historique} />
                </Panneau>
              )}
              <Panneau titre="Choisir le seuil de confiance (RM2)" plein className="lg:col-span-2">
                <ParSeuil parSeuil={mesures.par_seuil} />
                <p className="px-4 py-2 text-xs text-base-content/70">
                  Monter le seuil rend le modèle plus juste sur les images qu'il garde, mais en envoie davantage au
                  praticien comme incertaines.
                </p>
              </Panneau>
            </div>
          ) : (
            <p className="text-sm text-base-content/70">Pas de mesures pour ce domaine dans le rapport de {detail.version}.</p>
          )}
        </div>
      )}
    </>
  )
}
