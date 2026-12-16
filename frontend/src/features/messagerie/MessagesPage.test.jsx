import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import MessagesPage from './MessagesPage'

vi.mock('react-router', async (original) => ({ ...(await original()), useOutletContext: () => ({ id: 'moi', role: 'patient' }) }))
vi.mock('./contextes', () => ({ useEvenements: () => {} }))
vi.mock('./Conversation', () => ({ default: ({ analyseId }) => <p>Discussion {analyseId}</p> }))
vi.mock('../auth/useRessource', () => ({
  useRessource: () => ({
    donnees: [
      { analyse: 'a1', interlocuteur: 'Dr Leila Ben Salah', localisation: 'dos', lien: '/espace/lesions/l1?analyse=a1', non_lus: 0, dernier: { texte: 'Bonjour', le: '2026-11-18T10:00:00Z', de_moi: true } },
      { analyse: 'a2', interlocuteur: 'Équipe médicale', localisation: 'main', lien: '/espace/lesions/l2?analyse=a2', non_lus: 2, dernier: { texte: 'Pas grave', le: '2026-11-18T09:00:00Z', de_moi: false } },
    ],
    recharger: () => {},
  }),
}))

// UNIT-F33 : la boîte de réception ouvre la plus récente et signale les non lus des autres
describe('MessagesPage', () => {
  it('ouvre la conversation la plus récente puis celle que l’on choisit', () => {
    render(
      <MemoryRouter>
        <MessagesPage />
      </MemoryRouter>,
    )

    expect(screen.getByText('Discussion a1')).toBeInTheDocument()
    expect(screen.getByText('Vous :', { exact: false })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Équipe médicale.*2.*non lu/ })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Équipe médicale/ }))

    expect(screen.getByText('Discussion a2')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /non lu/ })).not.toBeInTheDocument()
  })
})
