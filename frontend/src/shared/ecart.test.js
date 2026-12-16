import { describe, expect, it } from 'vitest'
import { ecart } from './ecart'

// UNIT-F05 à F09 : table de décision sens de l'écart × « monter est-il une bonne nouvelle ? »
describe('ecart', () => {
  it('sans période précédente, aucune comparaison', () => {
    expect(ecart(10, null)).toBeNull()
  })

  it('valeurs égales : stable et neutre', () => {
    expect(ecart(10, 10)).toEqual({ texte: 'Stable vs période précédente', ton: 'neutre' })
  })

  it('hausse favorable : bonne nouvelle', () => {
    expect(ecart(80, 75, { hausseFavorable: true, unite: ' pts' })).toEqual({
      texte: '▲ +5 pts vs période précédente',
      ton: 'bon',
    })
  })

  it('hausse défavorable (ex. taux incertain) : mauvaise nouvelle', () => {
    expect(ecart(40, 30, { hausseFavorable: false }).ton).toBe('mauvais')
  })

  it('baisse défavorable quand monter est favorable', () => {
    expect(ecart(70, 75, { hausseFavorable: true })).toEqual({
      texte: '▼ -5 vs période précédente',
      ton: 'mauvais',
    })
  })

  it('sans préférence, une hausse reste neutre', () => {
    expect(ecart(12, 10).ton).toBe('neutre')
  })
})
