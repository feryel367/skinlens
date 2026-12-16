import { aujourdhui, STATUTS, TYPES_IMAGE } from '../../shared/format'

const options = (libelles) =>
  Object.entries(libelles).map(([valeur, libelle]) => (
    <option key={valeur} value={valeur}>
      {libelle}
    </option>
  ))

/** Recherche à la validation du champ, filtres dès qu'ils changent. `classes` : praticien seulement. */
export default function BarreFiltres({ filtres, filtrer, placeholder, classes }) {
  const choisir = (nom) => (evenement) => filtrer({ [nom]: evenement.target.value })
  const rechercher = (evenement) => {
    evenement.preventDefault()
    filtrer({ q: new FormData(evenement.currentTarget).get('q').trim() })
  }

  return (
    <div className="mb-4 flex flex-wrap items-end gap-2 rounded-box border border-base-300 bg-base-100 p-3">
      <form onSubmit={rechercher} role="search" className="join">
        <input
          name="q"
          type="search"
          aria-label="Rechercher"
          placeholder={placeholder}
          defaultValue={filtres.q}
          maxLength={100}
          className="input input-sm join-item"
        />
        <button type="submit" className="btn btn-sm join-item">Rechercher</button>
      </form>
      <select aria-label="Statut" value={filtres.statut} onChange={choisir('statut')} className="select select-sm w-auto">
        <option value="">Tous les statuts</option>
        {options(STATUTS)}
      </select>
      <select aria-label="Type d'image" value={filtres.type_image} onChange={choisir('type_image')} className="select select-sm w-auto">
        <option value="">Tous les types</option>
        {options(TYPES_IMAGE)}
      </select>
      {classes && (
        <select aria-label="Classe" value={filtres.classe} onChange={choisir('classe')} className="select select-sm w-auto">
          <option value="">Toutes les classes</option>
          {classes.map(({ code, libelle }) => (
            <option key={code} value={code}>
              {libelle}
            </option>
          ))}
        </select>
      )}
      <label className="text-xs text-base-content/70">
        Du
        <input type="date" value={filtres.du} max={filtres.au || aujourdhui()} onChange={choisir('du')} className="input input-sm mt-1 block w-auto" />
      </label>
      <label className="text-xs text-base-content/70">
        Au
        <input type="date" value={filtres.au} min={filtres.du} max={aujourdhui()} onChange={choisir('au')} className="input input-sm mt-1 block w-auto" />
      </label>
    </div>
  )
}
