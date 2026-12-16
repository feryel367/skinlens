import { useId } from 'react'

/** Choix exclusif en boutons collés, avec de vrais boutons radio (clavier, lecteur d'écran). */
export default function Segments({ libelle, valeur, onChange, options, className = '' }) {
  const nom = useId()
  return (
    <div role="radiogroup" aria-label={libelle} className={`join ${className}`}>
      {options.map(([cle, texte]) => (
        <input
          key={cle}
          type="radio"
          name={nom}
          aria-label={texte}
          checked={valeur === cle}
          onChange={() => onChange(cle)}
          className="join-item btn btn-sm"
        />
      ))}
    </div>
  )
}
