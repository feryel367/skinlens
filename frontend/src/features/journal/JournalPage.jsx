import { aujourdhui, formaterDateHeure } from '../../shared/format'
import { useFiltres } from '../../shared/hooks/useFiltres'
import EchecChargement from '../../shared/ui/EchecChargement'
import EntetePage from '../../shared/ui/EntetePage'
import ListeVide from '../../shared/ui/ListeVide'
import Pagination from '../../shared/ui/Pagination'
import Panneau from '../../shared/ui/Panneau'
import { useRessource } from '../auth/useRessource'

const ACTIONS = {
  soumission: 'Soumission',
  consultation: "Consultation de l'image",
  validation: 'Validation',
  lecture: 'Lecture du résultat',
  export: 'Export PDF',
  suppression: 'Suppression',
}
const ROLES = { patient: 'Patient', praticien: 'Praticien', admin: 'Administrateur' }

export default function JournalPage() {
  const { filtres, filtrer, allerA, requete } = useFiltres({ q: '', action: '', analyse: '', du: '', au: '' })
  const { donnees, erreur, reessayer } = useRessource(`/journal/?${requete}`)
  const choisir = (nom) => (evenement) => filtrer({ [nom]: evenement.target.value })
  const rechercher = (evenement) => {
    evenement.preventDefault()
    filtrer({ q: new FormData(evenement.currentTarget).get('q').trim() })
  }

  return (
    <>
      <EntetePage titre="Journal d'audit" sousTitre="Qui a accédé à quelle analyse, et quand (RM5)" />
      <div className="mb-4 flex flex-wrap items-end gap-2 rounded-box border border-base-300 bg-base-100 p-3">
        <form onSubmit={rechercher} role="search" className="join">
          <input
            name="q"
            type="search"
            aria-label="E-mail de l'utilisateur"
            placeholder="E-mail"
            defaultValue={filtres.q}
            className="input input-sm join-item"
          />
          <button type="submit" className="btn btn-sm join-item">Rechercher</button>
        </form>
        <select aria-label="Action" value={filtres.action} onChange={choisir('action')} className="select select-sm w-auto">
          <option value="">Toutes les actions</option>
          {Object.entries(ACTIONS).map(([valeur, libelle]) => (
            <option key={valeur} value={valeur}>
              {libelle}
            </option>
          ))}
        </select>
        <label className="text-xs text-base-content/70">
          Du
          <input
            type="date"
            value={filtres.du}
            max={filtres.au || aujourdhui()}
            onChange={choisir('du')}
            className="input input-sm mt-1 block w-auto"
          />
        </label>
        <label className="text-xs text-base-content/70">
          Au
          <input
            type="date"
            value={filtres.au}
            min={filtres.du}
            max={aujourdhui()}
            onChange={choisir('au')}
            className="input input-sm mt-1 block w-auto"
          />
        </label>
      </div>
      {filtres.analyse && (
        <p className="mb-4 text-sm">
          Toutes les traces de l'analyse <code>{filtres.analyse.slice(0, 8)}</code> ·{' '}
          <button onClick={() => filtrer({ analyse: '' })} className="link">
            retirer ce filtre
          </button>
        </p>
      )}
      {erreur && <EchecChargement erreur={erreur} onReessayer={reessayer} />}
      {!erreur && !donnees && <p className="loading loading-dots text-primary" role="status" />}
      {donnees?.count === 0 && <ListeVide message="Aucune trace ne correspond." />}
      {donnees?.count > 0 && (
        <Panneau titre={`${donnees.count} trace${donnees.count > 1 ? 's' : ''}`} plein>
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Date</th>
                <th>Utilisateur</th>
                <th>Rôle</th>
                <th>Action</th>
                <th>Analyse</th>
              </tr>
            </thead>
            <tbody>
              {donnees.results.map((trace) => (
                <tr key={trace.id}>
                  <td className="whitespace-nowrap tabular-nums">{formaterDateHeure(trace.le)}</td>
                  <td>{trace.utilisateur}</td>
                  <td>{ROLES[trace.role]}</td>
                  <td>{trace.action}</td>
                  <td>
                    <button
                      onClick={() => filtrer({ analyse: trace.analyse })}
                      title="Voir toutes les traces de cette analyse"
                      className="link font-mono text-xs"
                    >
                      {trace.analyse.slice(0, 8)}
                    </button>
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
