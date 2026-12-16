import { describe, expect, it } from 'vitest'
import { texteAEcouter } from './aVoixHaute'

const ancienne = '2026-01-01T00:00:00Z'
const mel = { libelle: 'Mélanome', est_maligne: true }

// UNIT-F24 : la lecture à voix haute dit ce que l'écran montre, sans révéler un résultat masqué (RM2)
describe('texteAEcouter', () => {
  it('lit le résultat certain avec la mise en garde', () => {
    const texte = texteAEcouter({
      statut: 'analysee',
      cree_le: ancienne,
      resultat: { classe: mel, probabilites: [{ classe: 'Mélanome', valeur: 0.9 }] },
    })
    expect(texte).toContain('Mélanome, avec une confiance de 90 %')
    expect(texte).toContain('pas un diagnostic')
  })

  it('ne dit rien de la classe quand le résultat est masqué', () => {
    const texte = texteAEcouter({ statut: 'analysee', cree_le: ancienne, resultat: null })
    expect(texte).toMatch(/praticien va examiner/)
  })

  it("lit l'avis du praticien en priorité", () => {
    const validation = { classe: mel, commentaire: 'Consultation sous 15 jours.' }
    expect(texteAEcouter({ statut: 'validee', cree_le: ancienne, validation, resultat: null })).toBe(
      'Avis du praticien : Mélanome. À montrer rapidement à un médecin. Consultation sous 15 jours.',
    )
  })
})
