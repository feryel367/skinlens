import { useState } from 'react'
import { Link } from 'react-router'
import Attente from '../../shared/ui/Attente'
import EchecChargement from '../../shared/ui/EchecChargement'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'
import CarteAnalyse from './CarteAnalyse'
import { analysePrevue } from './enCours'

export default function ListeAnalyses({ lesionId, onChange }) {
  const [page, setPage] = useState(1)
  const chemin = `/lesions/${lesionId}/analyses/?page=${page}`
  const [enCours, setEnCours] = useState(false)
  // Tant qu'une photo est entre les mains du modèle (via n8n), la liste se met à jour seule.
  const { donnees, erreur, reessayer, recharger } = useRessource(chemin, { intervalle: enCours ? 2000 : 0 })
  const attend = Boolean(donnees?.results.some(analysePrevue))
  if (attend !== enCours) setEnCours(attend)

  const apresChangement = () => {
    setPage(1)
    recharger()
    onChange()
  }

  return (
    <Panneau
      titre="Images et résultats"
      className="mt-4"
      action={
        <Link
          to={`/espace/lesions/${lesionId}/analyses/nouvelle`}
          viewTransition
          className="btn btn-primary btn-sm"
        >
          Ajouter une image
        </Link>
      }
    >
      {erreur && <EchecChargement erreur={erreur} onReessayer={reessayer} />}
      {!erreur && !donnees && <Attente />}
      {donnees?.count === 0 && <ListeVide message="Aucune image pour cette lésion." />}
      {donnees?.count > 0 && (
        <ul className="-my-4 divide-y divide-base-200">
          {donnees.results.map((analyse) => (
            <CarteAnalyse key={analyse.id} analyse={analyse} onChange={apresChangement} />
          ))}
        </ul>
      )}
      {donnees?.count > 0 && (
        <p className="mt-6 text-xs text-base-content/70">
          Aide au triage : ce résultat n'est pas un diagnostic et ne remplace pas un médecin.
        </p>
      )}
      {donnees && <Pagination page={page} total={donnees.count} onChange={setPage} />}
    </Panneau>
  )
}
