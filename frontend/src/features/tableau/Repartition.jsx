import { pourcent } from '../../shared/format'

/** Tableau compact : libellé, effectif, part, et une barre d'une seule teinte pour comparer. */
export default function Repartition({ lignes, entete }) {
  const total = lignes.reduce((somme, l) => somme + l.valeur, 0)
  const max = Math.max(1, ...lignes.map((l) => l.valeur))
  return (
    <table className="table table-sm">
      <thead>
        <tr>
          <th>{entete}</th>
          <th className="text-right">Nombre</th>
          <th className="text-right">Part</th>
          <th className="w-2/5">
            <span className="sr-only">Proportion</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {lignes.map(({ libelle, valeur, note }, rang) => (
          <tr key={libelle}>
            <td>
              {libelle}
              {note && <span className="ml-2 text-xs text-error">{note}</span>}
            </td>
            <td className="text-right tabular-nums">{valeur}</td>
            <td className="text-right tabular-nums text-base-content/70">{total ? pourcent(valeur / total) : '–'}</td>
            <td>
              <div className="h-1.5 rounded-full bg-base-200">
                <div
                  className="etire h-full rounded-full bg-primary/80"
                  style={{ width: `${(valeur / max) * 100}%`, '--rang': rang }}
                />
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
