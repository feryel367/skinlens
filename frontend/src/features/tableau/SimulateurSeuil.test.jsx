import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { describe, expect, it } from 'vitest'
import AFaire from '../espace/AFaire'
import { taches } from '../espace/taches'
import SimulateurSeuil from './SimulateurSeuil'

const HEURE = 36e5
const PAR_SEUIL = {
  0.5: { couverture: 0.84, justesse: 0.67 },
  0.7: { couverture: 0.58, justesse: 0.79 },
  0.9: { couverture: 0.27, justesse: 0.95 },
}

// UNIT-F30 : le simulateur part du seuil en service et suit le curseur
describe('SimulateurSeuil', () => {
  it('montre le compromis couverture / justesse au seuil choisi', () => {
    render(<SimulateurSeuil test={{ dermoscopique: { par_seuil: PAR_SEUIL } }} seuilEnService={0.7} />)

    expect(screen.getByText('Seuil en service')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /Couverture : 58 %/ })).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText(/Seuil de confiance/), { target: { value: '2' } })

    expect(screen.getByRole('img', { name: /Justesse : 95 %/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Revenir au seuil en service/ })).toBeInTheDocument()
  })

  it('le dit quand le rapport du modèle ne contient pas de mesures par seuil', () => {
    render(<SimulateurSeuil test={{ dermoscopique: {} }} seuilEnService={0.7} />)

    expect(screen.getByText(/pas de mesures par seuil/)).toBeInTheDocument()
  })
})

// UNIT-F31 : « À faire aujourd'hui » met la lésion suspecte, puis le message, avant le retard
describe('AFaire', () => {
  const maintenant = Date.now()
  const analyse = (id, heures, maligne = false) => ({
    id,
    patient: `Patient ${id}`,
    cree_le: new Date(maintenant - heures * HEURE).toISOString(),
    resultat: { classe: { libelle: maligne ? 'Mélanome' : 'Nævus', est_maligne: maligne } },
  })
  const message = { id: 9, sujet: 'message', lue: false, titre: 'Nouveau message de Sara', texte: 'Bonjour', lien: '/espace/revue/c', cree_le: new Date(maintenant).toISOString() }

  it('signale une image atypique avant les retards', () => {
    const atypique = { ...analyse('d', 50), image_atypique: true }
    const liste = taches([atypique], [], maintenant)

    expect(liste.map((t) => t.cle)).toEqual(['atypique-d'])
  })

  it('classe par urgence, une ligne par analyse', () => {
    const liste = taches([analyse('a', 50), analyse('b', 2, true), analyse('c', 1)], [message], maintenant)

    expect(liste.map((t) => t.cle)).toEqual(['suspecte-b', 'message-9', 'delai-a'])
  })

  it('propose de répondre au patient', () => {
    render(
      <MemoryRouter>
        <AFaire analyses={[]} notifications={[message]} maintenant={maintenant} />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: 'Répondre' })).toHaveAttribute('href', '/espace/revue/c')
  })
})
