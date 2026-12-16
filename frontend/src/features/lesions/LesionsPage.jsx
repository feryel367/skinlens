import { useState } from 'react'
import { Link } from 'react-router'
import { formaterDate } from '../../shared/format'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'
import { LOCALISATIONS } from './localisations'

export default function LesionsPage() {
  const [page, setPage] = useState(1)
  const { donnees, erreur, reessayer } = useRessource(`/lesions/?page=${page}`)

  if (erreur) return <EchecChargement erreur={erreur} onReessayer={reessayer} />
  if (!donnees) return <Attente />

  return (
    <>
      <EntetePage titre="Mes lésions">
        <Link to="/espace/lesions/nouvelle" viewTransition className="btn btn-primary btn-sm">
          Nouvelle lésion
        </Link>
      </EntetePage>
      {donnees.count === 0 ? (
        <ListeVide message="Aucune lésion pour le moment." />
      ) : (
        <Panneau titre={`${donnees.count} lésion${donnees.count > 1 ? 's' : ''}`} plein>
        <ul className="divide-y divide-base-200">
          {donnees.results.map((lesion) => (
            <li key={lesion.id}>
              <Link
                to={`/espace/lesions/${lesion.id}`}
                viewTransition
                className="flex items-center justify-between gap-4 px-4 py-3 hover:bg-base-200"
              >
                <span>
                  <span className="block font-medium">{LOCALISATIONS[lesion.localisation]}</span>
                  <span className="text-sm text-base-content/70">
                    Ajoutée le {formaterDate(lesion.cree_le)}
                  </span>
                </span>
                <span className="badge badge-outline">
                  {lesion.nombre_analyses} image{lesion.nombre_analyses > 1 && 's'}
                </span>
              </Link>
            </li>
          ))}
        </ul>
        </Panneau>
      )}
      <Pagination page={page} total={donnees.count} onChange={setPage} />
    </>
  )
}
