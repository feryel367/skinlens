import { pourcent } from '../../shared/format'

export default function Probabilites({ probabilites }) {
  return (
    <ul className="space-y-1 text-sm">
      {probabilites.map((ligne) => (
        <li key={ligne.classe} className="grid grid-cols-[1fr_6rem_3rem] items-center gap-2">
          <span>{ligne.classe}</span>
          <progress className="progress progress-primary" value={ligne.valeur} max="1" />
          <span className="text-right tabular-nums">{pourcent(ligne.valeur)}</span>
        </li>
      ))}
    </ul>
  )
}
