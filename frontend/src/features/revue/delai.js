const DELAI_H = 48
const HEURE_MS = 36e5

/** Temps écoulé depuis la réception, sur les 48 h du délai d'avis : vert, puis orange, puis rouge. */
export function delai(creeLe, maintenant) {
  const heures = (maintenant - new Date(creeLe)) / HEURE_MS
  const reste = Math.ceil(DELAI_H - heures)
  if (reste <= 0) return { ratio: 1, couleur: 'text-error', texte: 'Hors délai' }
  return {
    ratio: heures / DELAI_H,
    couleur: heures < DELAI_H / 2 ? 'text-success' : 'text-warning',
    texte: `Reste ${reste} h`,
  }
}
