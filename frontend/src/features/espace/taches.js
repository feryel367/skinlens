import { ilYaTemps } from '../../shared/format'
import { Alerte, Bulle, Horloge } from '../../shared/ui/icones'
import { delai } from '../revue/delai'

/** Ce qui attend le praticien aujourd'hui, le plus urgent en haut. */
export function taches(analyses, notifications, maintenant) {
  const liste = []
  const vues = new Set()
  const ajouter = (analyse, tache) => {
    if (vues.has(analyse.id)) return
    vues.add(analyse.id)
    liste.push(tache)
  }
  const examiner = (a) => ({ vers: `/espace/revue/${a.id}`, texte: 'Examiner' })

  for (const a of analyses.filter((a) => a.resultat?.classe.est_maligne)) {
    ajouter(a, {
      cle: `suspecte-${a.id}`,
      priorite: 0,
      ton: 'danger',
      Icone: Alerte,
      titre: `${a.resultat.classe.libelle} suspecté`,
      detail: `${a.patient} · ${delai(a.cree_le, maintenant).texte.toLowerCase()}`,
      action: examiner(a),
    })
  }
  // Le modèle ne reconnaît pas l'image : gardée pour le praticien plutôt que rejetée, à juger vite.
  for (const a of analyses.filter((a) => a.image_atypique)) {
    ajouter(a, {
      cle: `atypique-${a.id}`,
      priorite: 1,
      ton: 'attention',
      Icone: Alerte,
      titre: 'Image atypique à vérifier',
      detail: `${a.patient} · le modèle ne la reconnaît pas`,
      action: examiner(a),
    })
  }
  for (const a of analyses) {
    const { couleur, texte } = delai(a.cree_le, maintenant)
    if (couleur === 'text-success') continue
    ajouter(a, {
      cle: `delai-${a.id}`,
      priorite: couleur === 'text-error' ? 2 : 3,
      ton: couleur === 'text-error' ? 'danger' : 'attention',
      Icone: Horloge,
      titre: couleur === 'text-error' ? 'Avis hors délai' : `Délai d'avis : ${texte.toLowerCase()}`,
      detail: `${a.patient} · reçue ${ilYaTemps(a.cree_le, maintenant)}`,
      action: examiner(a),
    })
  }
  for (const n of notifications.filter((n) => n.sujet === 'message' && !n.lue)) {
    liste.push({
      cle: `message-${n.id}`,
      priorite: 1, // un patient attend une réponse : avant les retards
      ton: 'info',
      Icone: Bulle,
      titre: n.titre,
      detail: `« ${n.texte} » · ${ilYaTemps(n.cree_le, maintenant)}`,
      action: { vers: n.lien, texte: 'Répondre' },
    })
  }
  return liste.sort((a, b) => a.priorite - b.priorite)
}
