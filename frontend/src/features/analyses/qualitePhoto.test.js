import { describe, expect, it } from 'vitest'
import { cadrage, conseil, gris, nettete, partDePeau } from './qualitePhoto'

const pixels = (n, [r, g, b]) => Uint8ClampedArray.from({ length: n * 4 }, (_, i) => [r, g, b, 255][i % 4])

// UNIT-F21 à F23 : guide photo en direct, mêmes règles que le contrôle qualité du serveur (RM3)
describe('qualitePhoto', () => {
  it('reconnaît la peau, claire comme foncée, et pas un mur gris', () => {
    expect(partDePeau(pixels(16, [224, 172, 150]))).toBe(1)
    expect(partDePeau(pixels(16, [90, 56, 40]))).toBe(1)
    expect(partDePeau(pixels(16, [128, 128, 128]))).toBe(0)
  })

  it('une image uniforme est floue, un damier est net', () => {
    const cote = 16
    expect(nettete(gris(pixels(cote * cote, [120, 120, 120])), cote)).toBe(0)
    const damier = Float32Array.from({ length: cote * cote }, (_, i) => ((i % cote) + Math.floor(i / cote)) % 2 ? 200 : 40)
    expect(nettete(damier, cote)).toBeGreaterThan(2)
  })

  it('donne le conseil le plus bloquant d’abord', () => {
    expect(conseil({ luminosite: 120, nettete: 9, peau: 0.5, cote: 2 }).message).toMatch(/trop peu définie/)
    expect(conseil({ luminosite: 10, nettete: 0, peau: 0 }).message).toMatch(/sombre/)
    expect(conseil({ luminosite: 120, nettete: 0, peau: 0 }).message).toMatch(/peau/)
    expect(conseil({ luminosite: 120, nettete: 0, peau: 0.5 }).message).toMatch(/floue/)
    expect(conseil({ luminosite: 120, nettete: 9, peau: 0.5 }).pret).toBe(true)
  })

  it('recadre au centre autour du cercle, jamais sous 224 px', () => {
    expect(cadrage(1920, 1080)).toEqual({ x: 580, y: 160, cote: 760 })
    expect(cadrage(320, 240).cote).toBe(224)
    expect(cadrage(200, 200)).toEqual({ x: 0, y: 0, cote: 200 })
  })
})
