import { render, renderHook, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import { useNouveaux } from '../../shared/hooks/useNouveaux'
import Compteur from '../../shared/ui/Compteur'
import SuiviAnalyse from '../analyses/SuiviAnalyse'
import CarteCorps from '../lesions/CarteCorps'
import { delai } from '../revue/delai'

const HEURE = 36e5

// UNIT-F24 : les lésions placées sur le corps, le nouvel avis signalé
describe('CarteCorps', () => {
  it('place un repère par zone et signale le nouvel avis', () => {
    const lesions = [
      { id: 'a', localisation: 'dos' },
      { id: 'b', localisation: 'dos' },
      { id: 'c', localisation: 'visage' },
    ]
    render(
      <MemoryRouter>
        <CarteCorps lesions={lesions} aLire={new Set(['c'])} />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: 'Dos : 2 lésions' })).toHaveAttribute('href', '/espace/lesions')
    expect(screen.getByRole('link', { name: 'Visage : 1 lésion, nouvel avis' })).toHaveAttribute('href', '/espace/lesions/c')
  })
})

// UNIT-F25 : le parcours d'une analyse dit l'étape en cours
describe('SuiviAnalyse', () => {
  it("annonce l'étape en cours", () => {
    render(<SuiviAnalyse statut="analysee" />)

    expect(screen.getByRole('list', { name: 'Étape en cours : avis du praticien' })).toBeInTheDocument()
  })
})

// UNIT-F26 : délai d'avis de 48 h, en couleur et en mots
describe('delai', () => {
  it('passe du vert au rouge', () => {
    const maintenant = Date.now()

    expect(delai(maintenant - 10 * HEURE, maintenant)).toMatchObject({ couleur: 'text-success', texte: 'Reste 38 h' })
    expect(delai(maintenant - 30 * HEURE, maintenant)).toMatchObject({ couleur: 'text-warning', texte: 'Reste 18 h' })
    expect(delai(maintenant - 50 * HEURE, maintenant)).toMatchObject({ couleur: 'text-error', texte: 'Hors délai' })
  })
})

// UNIT-F27 : un chiffre défile, un texte reste tel quel ; une ligne arrivée est repérée
describe('animations de données', () => {
  it('affiche la valeur finale du compteur', () => {
    render(
      <p>
        <Compteur valeur="42 %" />
        <span>
          <Compteur valeur="–" />
        </span>
      </p>,
    )

    expect(screen.getByText('42 %')).toBeInTheDocument()
    expect(screen.getByText('–')).toBeInTheDocument()
  })

  it('repère les éléments nouveaux depuis le chargement précédent', () => {
    const { result, rerender } = renderHook(({ ids }) => useNouveaux(ids), { initialProps: { ids: null } })

    rerender({ ids: ['a', 'b'] })
    expect(result.current.size).toBe(0)
    rerender({ ids: ['c', 'a', 'b'] })
    expect([...result.current]).toEqual(['c'])
  })
})
