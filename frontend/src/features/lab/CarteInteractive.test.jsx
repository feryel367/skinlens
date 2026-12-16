import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import CarteInteractive from './CarteInteractive'

vi.mock('../auth/useFichier', () => ({ useFichier: (chemin) => ({ source: `blob:${chemin}`, echec: false }) }))

const scores = [
  { code: 'mel', libelle: 'Mélanome', valeur: 0.62 },
  { code: 'nv', libelle: 'Nævus', valeur: 0.3 },
  { code: 'bkl', libelle: 'Kératose bénigne', valeur: 0.05 },
]

// UNIT-F19 à F20 : Grad-CAM par classe, le praticien choisit la classe et l'opacité
describe('CarteInteractive', () => {
  it('montre la carte de la classe choisie', () => {
    render(<CarteInteractive id="a1" classes={['mel', 'nv', 'bkl']} scores={scores} />)

    expect(screen.getByRole('radio', { name: 'Mélanome · 62 %' })).toHaveAttribute('aria-checked', 'true')
    fireEvent.click(screen.getByRole('radio', { name: 'Nævus · 30 %' }))

    const carte = screen.getByAltText('Zones qui font pencher vers « Nævus »')
    expect(carte).toHaveAttribute('src', 'blob:/revue/analyses/a1/carte/?classe=nv')
  })

  it("règle l'opacité de la carte", () => {
    render(<CarteInteractive id="a1" classes={['mel']} scores={scores} />)

    fireEvent.change(screen.getByLabelText(/Opacité de la carte/), { target: { value: '30' } })

    expect(screen.getByAltText('Zones qui font pencher vers « Mélanome »')).toHaveStyle({ opacity: '0.3' })
  })
})
