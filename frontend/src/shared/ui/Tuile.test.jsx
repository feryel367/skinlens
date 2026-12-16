import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import Tuile from './Tuile'

const afficher = (props) =>
  render(
    <MemoryRouter>
      <Tuile libelle="En attente d'avis" valeur={11} {...props} />
    </MemoryRouter>,
  )

// UNIT-F13 à F15 : une tuile dit combien, par rapport à quoi, et que faire
describe('Tuile', () => {
  it('affiche le libellé et la valeur', () => {
    afficher()

    expect(screen.getByText("En attente d'avis")).toBeInTheDocument()
    expect(screen.getByText('11')).toBeInTheDocument()
  })

  it("donne le statut en mots, pas seulement en couleur (accessibilité)", () => {
    afficher({ statut: { niveau: 'alerte', texte: 'Au-delà de 48 h' } })

    expect(screen.getByText('Au-delà de 48 h')).toBeInTheDocument()
  })

  it('devient un lien quand une action est proposée', () => {
    afficher({ lien: { vers: '/espace/revue', texte: 'Voir la file' } })

    expect(screen.getByRole('link')).toHaveAttribute('href', '/espace/revue')
  })
})
