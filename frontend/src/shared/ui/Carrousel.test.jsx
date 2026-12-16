import { act, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import Carrousel, { Annonce } from './Carrousel'

const diapo = (n) => ({
  cle: `d${n}`,
  titre: `Annonce ${n}`,
  contenu: <Annonce etiquette="Nouveau" titre={`Titre ${n}`} />,
})

const afficher = (diapositives) =>
  render(
    <MemoryRouter>
      <Carrousel libelle="À la une" diapositives={diapositives} />
    </MemoryRouter>,
  )

// UNIT-F21 à F23 : les nouveautés en diapositives, accessibles et pilotables
describe('Carrousel', () => {
  it('annonce la diapositive courante et passe à la suivante', () => {
    afficher([diapo(1), diapo(2), diapo(3)])

    expect(screen.getByRole('group', { name: '1 sur 3' })).toHaveTextContent('Titre 1')
    fireEvent.click(screen.getByRole('button', { name: 'Diapositive suivante' }))
    expect(screen.getByRole('group', { name: '2 sur 3' })).toHaveTextContent('Titre 2')
    fireEvent.click(screen.getByRole('button', { name: 'Diapositive 1 : Annonce 1' }))
    expect(screen.getByRole('group', { name: '1 sur 3' })).toBeInTheDocument()
  })

  it('défile tout seul, même avec les animations réduites, et suit les flèches du clavier', () => {
    vi.useFakeTimers()
    afficher([diapo(1), diapo(2), diapo(3)])

    act(() => vi.advanceTimersByTime(6100)) // 4 s, ou 6 s avec les animations réduites
    expect(screen.getByRole('group', { name: '2 sur 3' })).toBeInTheDocument()
    vi.useRealTimers()

    fireEvent.keyDown(screen.getByRole('group', { name: '2 sur 3' }), { key: 'ArrowLeft' })
    expect(screen.getByRole('group', { name: '1 sur 3' })).toBeInTheDocument()
  })

  it('se met en pause sur demande', () => {
    afficher([diapo(1), diapo(2)])

    fireEvent.click(screen.getByRole('button', { name: 'Mettre en pause le défilement' }))

    expect(screen.getByRole('button', { name: 'Reprendre le défilement' })).toBeInTheDocument()
  })

  it("n'affiche aucune commande pour une seule annonce", () => {
    afficher([diapo(1)])

    expect(screen.getByText('Titre 1')).toBeInTheDocument()
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })
})
