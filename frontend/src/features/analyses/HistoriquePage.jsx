import { useFiltres } from '../../shared/hooks/useFiltres'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'
import BarreFiltres from './BarreFiltres'
import CarteAnalyse from './CarteAnalyse'

const FILTRES_VIDES = { q: '', statut: '', type_image: '', du: '', au: '' }

export default function HistoriquePage() {
  const { filtres, filtrer, allerA, requete } = useFiltres(FILTRES_VIDES)
  const { donnees, erreur, reessayer, recharger } = useRessource(`/analyses/?${requete}`)

  return (
    <>
      <EntetePage titre="Historique" />
      <BarreFiltres filtres={filtres} filtrer={filtrer} placeholder="Description de la lésion" />
      {erreur && <EchecChargement erreur={erreur} onReessayer={reessayer} />}
      {!erreur && !donnees && <p className="loading loading-dots text-primary" role="status" />}
      {donnees?.count === 0 && <ListeVide message="Aucune analyse ne correspond." />}
      {donnees?.count > 0 && (
        <Panneau titre={`${donnees.count} analyse${donnees.count > 1 ? 's' : ''}`}>
          <ul className="-my-4 divide-y divide-base-200">
            {donnees.results.map((analyse) => (
              <CarteAnalyse key={analyse.id} analyse={analyse} onChange={recharger} avecLienLesion />
            ))}
          </ul>
        </Panneau>
      )}
      {donnees && <Pagination page={filtres.page} total={donnees.count} onChange={allerA} />}
    </>
  )
}
