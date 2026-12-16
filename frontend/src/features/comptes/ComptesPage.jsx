import { useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'
import LigneCompte from './LigneCompte'

export default function ComptesPage() {
  const moi = useOutletContext()
  const [filtres, setFiltres] = useState({ search: '', role: '', page: 1 })
  const parametres = new URLSearchParams(Object.entries(filtres).filter(([, valeur]) => valeur))
  const { donnees, erreur, reessayer, recharger } = useRessource(`/comptes/?${parametres}`)

  const filtrer = (changement) => setFiltres((actuels) => ({ ...actuels, ...changement, page: 1 }))
  const rechercher = (evenement) => {
    evenement.preventDefault()
    filtrer({ search: new FormData(evenement.currentTarget).get('search') })
  }

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!donnees) return <Attente />

  return (
    <>
      <EntetePage titre="Comptes" sousTitre="Patients, praticiens et administrateurs">
        <Link to="/espace/comptes/nouveau-praticien" viewTransition className="btn btn-primary btn-sm">
          Nouveau praticien
        </Link>
      </EntetePage>
      <div className="mb-4 flex flex-wrap gap-2 rounded-box border border-base-300 bg-base-100 p-3">
        <form onSubmit={rechercher} role="search" className="join">
          <input
            name="search"
            type="search"
            aria-label="Rechercher un compte"
            placeholder="Nom ou e-mail"
            defaultValue={filtres.search}
            className="input input-sm join-item"
          />
          <button type="submit" className="btn btn-sm join-item">Rechercher</button>
        </form>
        <select
          aria-label="Filtrer par rôle"
          value={filtres.role}
          onChange={(evenement) => filtrer({ role: evenement.target.value })}
          className="select select-sm w-auto"
        >
          <option value="">Tous les rôles</option>
          <option value="patient">Patient</option>
          <option value="praticien">Praticien</option>
          <option value="admin">Administrateur</option>
        </select>
      </div>
      {donnees.count === 0 ? (
        <ListeVide message="Aucun compte ne correspond." />
      ) : (
        <Panneau titre={`${donnees.count} compte${donnees.count > 1 ? 's' : ''}`} plein>
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Nom</th>
                <th>E-mail</th>
                <th>Rôle</th>
                <th>État</th>
                <th>
                  <span className="sr-only">Action</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {donnees.results.map((compte) => (
                <LigneCompte
                  key={compte.id}
                  compte={compte}
                  estMoi={compte.id === moi.id}
                  onChange={recharger}
                />
              ))}
            </tbody>
          </table>
        </Panneau>
      )}
      <Pagination
        page={filtres.page}
        total={donnees.count}
        onChange={(page) => setFiltres((actuels) => ({ ...actuels, page }))}
      />
    </>
  )
}
