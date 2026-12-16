import { useId, useState } from 'react'

const STYLES = { input: 'input', select: 'select', textarea: 'textarea' }

function Oeil({ barre }) {
  return (
    <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
      {barre && <path d="M3 3l18 18" />}
    </svg>
  )
}

export default function Champ({ nom, libelle, erreurs, rang, as: Balise = 'input', ...attributs }) {
  const id = useId()
  const [visible, setVisible] = useState(false)
  const messages = erreurs[nom]
  const motDePasse = attributs.type === 'password'
  const style = attributs.type === 'file' ? 'file-input' : STYLES[Balise]
  return (
    <div style={{ '--rang': rang }}>
      <label htmlFor={id} className="text-sm text-base-content/70">
        {libelle}
      </label>
      <div className="relative">
        <Balise
          id={id}
          name={nom}
          required
          aria-invalid={Boolean(messages)}
          className={`${style} champ ${messages ? 'border-error' : 'border-base-300'}`}
          {...attributs}
          {...(motDePasse && { type: visible ? 'text' : 'password', style: { paddingRight: '2.75rem' } })}
        />
        {motDePasse && (
          // Le mot de passe saisi peut être relu avant l'envoi ; il reste masqué par défaut.
          <button
            type="button"
            onClick={() => setVisible(!visible)}
            aria-label={visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
            aria-pressed={visible}
            className="btn btn-ghost btn-sm btn-square absolute inset-y-0 right-1 my-auto text-base-content/70"
          >
            <Oeil barre={visible} />
          </button>
        )}
      </div>
      {messages && <span className="mt-1 block text-sm text-error">{messages.join(' ')}</span>}
    </div>
  )
}
