import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { joursContinus } from './jours'

// UNIT-F10 à F12 : les jours sans activité sont ajoutés à zéro jusqu'à aujourd'hui
describe('joursContinus', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-11-13T10:00:00'))
  })
  afterEach(() => vi.useRealTimers())

  it("comble les trous entre le premier jour et aujourd'hui", () => {
    const jours = joursContinus([{ jour: '2026-11-11', recues: 3, validees: 1 }])

    expect(jours.map((j) => [j.jour, j.recues])).toEqual([
      ['2026-11-11', 3],
      ['2026-11-12', 0],
      ['2026-11-13', 0],
    ])
  })

  it('part de la date de début de la période si elle est donnée', () => {
    const jours = joursContinus([{ jour: '2026-11-13', recues: 2, validees: 0 }], '2026-11-12')

    expect(jours).toHaveLength(2)
    expect(jours[0]).toEqual({ jour: '2026-11-12', recues: 0, validees: 0 })
  })

  it('sans aucune activité, renvoie une liste vide', () => {
    expect(joursContinus([])).toEqual([])
  })
})
