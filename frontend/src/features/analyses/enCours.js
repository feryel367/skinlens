const PATIENCE_MS = 3 * 60_000

/** Soumise depuis peu : le modèle est en train de l'analyser, pas en panne. */
export const analysePrevue = (analyse, maintenant = Date.now()) =>
  analyse.statut === 'soumise' && maintenant - new Date(analyse.cree_le) < PATIENCE_MS
