import { act, render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Conversation from './Conversation'

const ecouteurs = []
vi.mock('react-router', () => ({ useOutletContext: () => ({ id: 'moi', role: 'patient' }) }))
vi.mock('../auth/useApi', () => ({ useApi: () => vi.fn(() => Promise.resolve({})) }))
vi.mock('../auth/useRessource', () => ({
  useRessource: () => ({
    donnees: {
      praticien: 'Leila Ben Salah',
      patient: 'Sara Mejri',
      messages: [
        { id: 1, auteur: 'moi', role: 'patient', nom: 'Sara', texte: 'Est-ce grave ?', envoye_le: '2026-11-17T10:00:00Z', lu_le: '2026-11-17T10:05:00Z' },
      ],
    },
  }),
}))
vi.mock('./contextes', () => ({
  useTempsReel: () => ({ connecte: true, envoyer: vi.fn() }),
  useEvenements: (rappel) => ecouteurs.push(rappel),
}))

const recevoir = (evenement) => act(() => ecouteurs.at(-1)(evenement))

// UNIT-F28 et F29 : la discussion affiche le fil, le « lu », et les messages reçus en direct
describe('Conversation', () => {
  beforeEach(() => {
    ecouteurs.length = 0
  })

  it('affiche le fil, le praticien et « Lu » sous le dernier message lu', () => {
    render(<Conversation analyseId="a1" />)

    expect(screen.getByText('Dr Leila Ben Salah')).toBeInTheDocument()
    expect(screen.getByText('Est-ce grave ?')).toBeInTheDocument()
    expect(screen.getByText('Lu')).toBeInTheDocument()
    expect(screen.getByText('En direct')).toBeInTheDocument()
  })

  it('ajoute en direct la réponse et l’indicateur « écrit » de cette analyse seulement', () => {
    render(<Conversation analyseId="a1" />)

    recevoir({ type: 'ecrit', analyse: 'a1', role: 'praticien' })
    expect(screen.getByText(/est en train d'écrire/)).toBeInTheDocument()
    const reponse = { id: 2, analyse: 'a1', auteur: 'dr', role: 'praticien', nom: 'Leila', texte: 'Rien d’inquiétant.', envoye_le: '2026-11-17T10:06:00Z', lu_le: null }
    recevoir({ type: 'message', message: reponse })
    recevoir({ type: 'message', message: { ...reponse, id: 3, analyse: 'autre', texte: 'Autre analyse' } })

    expect(screen.getByText('Rien d’inquiétant.')).toBeInTheDocument()
    expect(screen.queryByText('Autre analyse')).not.toBeInTheDocument()
    expect(screen.queryByText(/est en train d'écrire/)).not.toBeInTheDocument()
  })
})
