import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it } from 'vitest'
import Recherche from './Recherche'

const DESTINATIONS = [
  { vers: '/espace', libelle: 'Tableau de bord', section: 'Pilotage' },
  { vers: '/espace/journal', libelle: "Journal d'audit", section: 'Pilotage' },
  { vers: '/espace/modeles', libelle: 'Modèles IA', section: 'Gestion' },
]

// UNIT-F32 : « Aller à une page » trouve sans accents et mène au premier résultat avec Entrée
describe('Recherche', () => {
  it('filtre sans tenir compte des accents puis navigue avec Entrée', () => {
    render(
      <MemoryRouter initialEntries={['/espace']}>
        <Recherche destinations={DESTINATIONS} />
        <Routes>
          <Route path="/espace" element={<p>Accueil</p>} />
          <Route path="/espace/modeles" element={<p>Page des modèles</p>} />
        </Routes>
      </MemoryRouter>,
    )
    const champ = screen.getByLabelText('Aller à une page')

    fireEvent.change(champ, { target: { value: 'modele' } })
    expect(screen.getByRole('link', { name: /Modèles IA/ })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Journal/ })).not.toBeInTheDocument()

    fireEvent.submit(champ.form)
    expect(screen.getByText('Page des modèles')).toBeInTheDocument()
  })
})
