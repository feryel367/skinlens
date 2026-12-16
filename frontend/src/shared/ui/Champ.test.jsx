import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Champ from './Champ'

const afficher = (type) => render(<Champ nom="password" libelle="Mot de passe" type={type} erreurs={{}} />)

// UNIT-F14 à F16 : le mot de passe est masqué par défaut et peut être relu à la demande
describe('Champ mot de passe', () => {
  it('masque le mot de passe par défaut', () => {
    afficher('password')
    expect(screen.getByLabelText('Mot de passe')).toHaveAttribute('type', 'password')
    expect(screen.getByRole('button', { name: 'Afficher le mot de passe' })).toHaveAttribute('aria-pressed', 'false')
  })

  it("l'affiche puis le masque de nouveau", () => {
    afficher('password')
    fireEvent.click(screen.getByRole('button', { name: 'Afficher le mot de passe' }))
    expect(screen.getByLabelText('Mot de passe')).toHaveAttribute('type', 'text')
    fireEvent.click(screen.getByRole('button', { name: 'Masquer le mot de passe' }))
    expect(screen.getByLabelText('Mot de passe')).toHaveAttribute('type', 'password')
  })

  it("n'ajoute pas de bouton aux autres champs", () => {
    afficher('email')
    expect(screen.queryByRole('button')).toBeNull()
  })
})
