import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import EvolutionLesion from './EvolutionLesion'

const analyses = [
  { id: 'c', cree_le: '2026-03-01T10:00:00Z', statut: 'validee', validation: { classe: { libelle: 'Nævus' } } },
  { id: 'b', cree_le: '2026-02-01T10:00:00Z', statut: 'analysee', resultat: { classe: { libelle: 'Nævus' } } },
  { id: 'a', cree_le: '2026-01-01T10:00:00Z', statut: 'soumise' },
]
let reponse = { results: analyses }
vi.mock('../auth/useRessource', () => ({ useRessource: () => ({ donnees: reponse }) }))
vi.mock('../auth/useFichier', () => ({ useFichier: (chemin) => ({ source: `blob:${chemin}`, echec: false }) }))

// UNIT-F25 : évolution de la lésion, la plus ancienne avant, la plus récente après
describe('EvolutionLesion', () => {
  it('compare la première et la dernière photo, puis une autre au choix', () => {
    render(<EvolutionLesion lesionId="l1" />)

    expect(screen.getByAltText('Photo du 01/01/2026')).toHaveAttribute('src', 'blob:/analyses/a/image/')
    expect(screen.getByAltText('Photo du 01/03/2026')).toHaveAttribute('src', 'blob:/analyses/c/image/')

    fireEvent.click(screen.getByRole('button', { name: /01\/02\/2026/ }))
    expect(screen.getByAltText('Photo du 01/02/2026')).toHaveAttribute('src', 'blob:/analyses/b/image/')

    fireEvent.change(screen.getByLabelText(/Glissez/), { target: { value: '30' } })
    expect(screen.getByAltText('Photo du 01/02/2026')).toHaveStyle({ clipPath: 'inset(0 70% 0 0)' })
  })

  it("ne s'affiche pas avec une seule photo", () => {
    reponse = { results: analyses.slice(0, 1) }
    const { container } = render(<EvolutionLesion lesionId="l1" />)
    expect(container).toBeEmptyDOMElement()
  })
})
