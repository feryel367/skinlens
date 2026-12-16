import { useRef } from 'react'

/** Le <dialog> natif gère le focus clavier et la touche Échap. */
export default function BoutonConfirmation({ libelle, question, onConfirmer, disabled, className }) {
  const dialogue = useRef(null)

  return (
    <>
      <button
        type="button"
        disabled={disabled}
        className={className}
        onClick={() => dialogue.current.showModal()}
      >
        {libelle}
      </button>
      <dialog ref={dialogue} className="modal">
        <div className="modal-box">
          <p>{question}</p>
          <form method="dialog" className="modal-action">
            <button type="submit" className="btn btn-ghost">Annuler</button>
            <button type="submit" className="btn btn-error" onClick={onConfirmer}>
              Confirmer
            </button>
          </form>
        </div>
      </dialog>
    </>
  )
}
