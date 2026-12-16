/** Écart avec la période précédente. `hausseFavorable` dit si monter est une bonne nouvelle. */
export function ecart(
  actuel,
  precedent,
  { hausseFavorable = null, unite = '', suffixe = 'vs période précédente' } = {},
) {
  if (precedent == null || actuel == null) return null
  const difference = Math.round((actuel - precedent) * 10) / 10
  if (difference === 0) return { texte: `Stable ${suffixe}`, ton: 'neutre' }
  const monte = difference > 0
  const ton = hausseFavorable == null ? 'neutre' : monte === hausseFavorable ? 'bon' : 'mauvais'
  return { texte: `${monte ? '▲ +' : '▼ '}${difference}${unite} ${suffixe}`, ton }
}
