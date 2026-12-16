import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import MesDonneesPage from './MesDonneesPage'

vi.mock('react-router', async (original) => ({ ...(await original()), useOutletContext: () => ({ email: 'sara@demo.tn', role: 'patient' }) }))
vi.mock('../auth/useApi', () => ({ useApi: () => vi.fn() }))
vi.mock('../auth/useSession', () => ({ useSession: () => ({ deconnecter: vi.fn(), getToken: vi.fn() }) }))
vi.mock('../auth/useRessource', () => ({
  useRessource: (chemin) => ({
    donnees:
      chemin === '/consentement/'
        ? { actif: true, donne_le: '2026-11-12T10:00:00Z' }
        : {
            consentements: [{ version: '1', donne_le: '2026-11-12T10:00:00Z', retire_le: null }],
            acces: [{ qui: 'Dr Leila Ben Salah', action: "Consultation de l'image", localisation: 'dos', le: '2026-11-16T14:20:00Z' }],
            lesions: 2,
            analyses: 4,
            messages: 3,
          },
    recharger: () => {},
  }),
}))

// UNIT-F34 : droits RGPD, qui a vu mes images, retrait expliqué, suppression confirmée par l'adresse
describe('MesDonneesPage', () => {
  it('montre les accès, explique le retrait et bloque la suppression sans confirmation', () => {
    render(
      <MemoryRouter>
        <MesDonneesPage />
      </MemoryRouter>,
    )

    expect(screen.getByRole('cell', { name: 'Dr Leila Ben Salah' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Retirer mon consentement' }))
    expect(screen.getByText(/restent visibles par le praticien/)).toBeInTheDocument()

    const supprimer = screen.getByRole('button', { name: 'Supprimer définitivement mon compte' })
    expect(supprimer).toBeDisabled()
    fireEvent.change(screen.getByLabelText(/retapez votre adresse/), { target: { value: 'SARA@demo.tn' } })
    expect(supprimer).toBeEnabled()
  })
})
