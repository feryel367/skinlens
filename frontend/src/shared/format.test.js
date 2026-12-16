import { describe, expect, it } from 'vitest'
import { formaterDuree, pourcent } from './format'

// UNIT-F01 à F03 : valeurs limites de chaque frontière (minutes → heures → jours)
describe('formaterDuree', () => {
  it.each([
    [0, '0 min'],
    [59, '59 min'], // juste sous la frontière des heures
    [60, '1 h'], // pile sur la frontière
    [48 * 60 - 1, '48 h'], // juste sous la frontière des jours
    [48 * 60, '2 j'], // pile sur la frontière
  ])('%i minutes → %s', (minutes, attendu) => {
    expect(formaterDuree(minutes)).toBe(attendu)
  })
})

// UNIT-F04 : un score est affiché en pourcentage entier
describe('pourcent', () => {
  it.each([
    [0, '0 %'],
    [0.7, '70 %'],
    [0.776, '78 %'],
    [1, '100 %'],
  ])('%f → %s', (valeur, attendu) => {
    expect(pourcent(valeur)).toBe(attendu)
  })
})
