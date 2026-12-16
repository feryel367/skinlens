export const formaterDate = (date) => new Date(date).toLocaleDateString('fr-FR')

export const formaterDateHeure = (date) =>
  new Date(date).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })

export const pourcent = (valeur) => `${Math.round(valeur * 100)} %`

/** La date du jour au format attendu par un champ date (AAAA-MM-JJ), en heure locale. */
export const aujourdhui = () => new Date().toLocaleDateString('en-CA')

export const ilYa = (jours) => new Date(Date.now() - jours * 864e5).toLocaleDateString('en-CA')

export const formaterDuree = (minutes) => {
  if (minutes < 60) return `${minutes} min`
  if (minutes < 48 * 60) return `${Math.round(minutes / 60)} h`
  return `${Math.round(minutes / 1440)} j`
}

/** « il y a 5 min » : `maintenant` est lu une fois par le composant, pas à chaque rendu. */
export const ilYaTemps = (date, maintenant) => {
  const minutes = Math.max(0, Math.round((maintenant - new Date(date)) / 60000))
  return minutes < 1 ? "à l'instant" : `il y a ${formaterDuree(minutes)}`
}

export const STATUTS = {
  soumise: 'Soumise',
  analysee: 'Analysée',
  validee: 'Validée',
  cloturee: 'Clôturée',
}

export const TYPES_IMAGE = { dermoscopique: 'Dermoscopique', smartphone: 'Smartphone' }
