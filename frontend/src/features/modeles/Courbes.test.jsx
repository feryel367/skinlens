import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Courbes from './Courbes'

const historique = [
  { phase: 'tete', perte_train: 1.4, perte_val: 1.2, ba_val: 0.55 },
  { phase: 'fine', perte_train: 0.9, perte_val: 0.8, ba_val: 0.71 },
  { phase: 'fine', perte_train: 0.6, perte_val: 0.85, ba_val: 0.68 },
]

// UNIT-F17 à F18 : les courbes d'apprentissage disent quelle époque a été gardée, et pourquoi
describe('Courbes', () => {
  it("marque l'époque gardée : la meilleure balanced accuracy du fine-tuning", () => {
    render(<Courbes historique={historique} />)

    expect(screen.getByRole('cell', { name: '2 (gardée)' })).toBeInTheDocument()
    expect(screen.getAllByText('fine-tuning').length).toBeGreaterThan(0)
  })

  it("donne les valeurs d'une époque au survol ou au clavier", () => {
    render(<Courbes historique={historique} />)

    fireEvent.focus(screen.getAllByLabelText('Époque 3')[0])

    expect(screen.getByText(/Époque 3 : entraînement 0\.60 · validation 0\.85/)).toBeInTheDocument()
  })
})
