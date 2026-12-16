import { Link } from 'react-router'
import { formaterDateHeure, STATUTS } from '../../shared/format'
import { useFiltres } from '../../shared/hooks/useFiltres'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import BarreFiltres from '../analyses/BarreFiltres'
import { useRessource } from '../auth/useRessource'
import { LOCALISATIONS } from '../lesions/localisations'
import PredictionCourte from './PredictionCourte'

// Par défaut, la file d'attente : les incertaines d'abord, puis les plus anciennes (US4.1).
const FILE = { q: '', statut: 'analysee', type_image: '', classe: '', du: '', au: '' }

export default function RevuePage() {
  const { filtres, filtrer, allerA, requete } = useFiltres(FILE)
  if (filtres.statut === 'analysee') requete.set('ordering', '-est_incertaine,cree_le')
  const { donnees, erreur, reessayer } = useRessource(`/revue/analyses/?${requete}`)
  const { donnees: classes } = useRessource('/classes/')

  return (
    <>
      <EntetePage
        titre={filtres.statut === 'analysee' ? "File d'attente" : 'Analyses'}
        sousTitre={filtres.statut === 'analysee' ? 'Incertaines en premier, puis les plus anciennes' : undefined}
      />
      <BarreFiltres
        filtres={filtres}
        filtrer={filtrer}
        placeholder="Patient ou description"
        classes={classes ?? []}
      />
      {erreur && <EchecChargement erreur={erreur} onReessayer={reessayer} />}
      {!erreur && !donnees && <p className="loading loading-dots text-primary" role="status" />}
      {donnees?.count === 0 && (
        <ListeVide
          message={filtres.statut === 'analysee' ? 'Aucune analyse en attente.' : 'Aucune analyse ne correspond.'}
        />
      )}
      {donnees?.count > 0 && (
        <Panneau titre={`${donnees.count} analyse${donnees.count > 1 ? 's' : ''}`} plein>
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Reçue le</th>
                <th>Patient</th>
                <th>Lésion</th>
                <th>Modèle</th>
                <th>Statut</th>
                <th>
                  <span className="sr-only">Action</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {donnees.results.map((analyse) => (
                <tr key={analyse.id} className="hover:bg-base-200">
                  <td className="whitespace-nowrap tabular-nums">{formaterDateHeure(analyse.cree_le)}</td>
                  <td>{analyse.patient}</td>
                  <td>{LOCALISATIONS[analyse.lesion.localisation]}</td>
                  <td>
                    <PredictionCourte analyse={analyse} />
                  </td>
                  <td>{STATUTS[analyse.statut]}</td>
                  <td className="text-right">
                    <Link to={`/espace/revue/${analyse.id}`} viewTransition className="btn btn-xs btn-primary btn-outline">
                      {analyse.statut === 'analysee' ? 'Examiner' : 'Ouvrir'}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panneau>
      )}
      {donnees && <Pagination page={filtres.page} total={donnees.count} onChange={allerA} />}
    </>
  )
}
