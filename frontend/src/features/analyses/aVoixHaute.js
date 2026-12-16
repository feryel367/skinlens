import { pourcent } from '../../shared/format'
import { analysePrevue } from './enCours'

const PAS_UN_DIAGNOSTIC = "Ce résultat n'est pas un diagnostic et ne remplace pas un médecin."

/** Le texte lu au patient : les mêmes informations que l'écran, dans le même ordre, rien de plus (RM2). */
export function texteAEcouter(analyse) {
  if (analysePrevue(analyse)) return 'Votre image est en cours d’analyse par le modèle.'
  if (analyse.statut === 'soumise') {
    return 'Analyse en attente : le service est momentanément indisponible. Vous pouvez relancer l’analyse.'
  }
  const { validation, resultat } = analyse
  if (validation) {
    const phrases = [`Avis du praticien : ${validation.classe.libelle}.`]
    if (validation.classe.est_maligne) phrases.push('À montrer rapidement à un médecin.')
    if (validation.commentaire) phrases.push(validation.commentaire)
    return phrases.join(' ')
  }
  if (!resultat) {
    return 'Le modèle n’est pas assez sûr de lui : un praticien va examiner votre image.'
  }
  const [premiere] = resultat.probabilites
  const phrases = [`Selon le modèle, la classe la plus probable est : ${premiere.classe}, avec une confiance de ${pourcent(premiere.valeur)}.`]
  if (resultat.classe.est_maligne) phrases.push('À montrer rapidement à un médecin.')
  phrases.push(PAS_UN_DIAGNOSTIC)
  return phrases.join(' ')
}
