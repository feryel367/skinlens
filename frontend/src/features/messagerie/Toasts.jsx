import { useCallback, useMemo, useState } from 'react'
import { useNavigate } from 'react-router'
import { Bulle, Cloche } from '../../shared/ui/icones'
import { ToastsContexte } from './contextes'

const DUREE = 6000

/** Petites annonces en bas à droite : une nouveauté arrive, un clic y mène. */
export function ToastsProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const naviguer = useNavigate()

  const montrer = useCallback((toast) => {
    const id = crypto.randomUUID()
    setToasts((liste) => [...liste.slice(-2), { ...toast, id }])
    setTimeout(() => setToasts((liste) => liste.filter((t) => t.id !== id)), DUREE)
  }, [])
  const valeur = useMemo(() => montrer, [montrer])

  return (
    <ToastsContexte.Provider value={valeur}>
      {children}
      <div className="fixed right-4 bottom-4 z-50 flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2" aria-live="polite">
        {toasts.map((toast) => (
          <button
            key={toast.id}
            type="button"
            onClick={() => {
              setToasts((liste) => liste.filter((t) => t.id !== toast.id))
              if (toast.lien) void naviguer(toast.lien)
            }}
            className="diapositive flex items-start gap-3 rounded-box border border-base-300 bg-base-100 p-3 text-left shadow-lg shadow-neutral/15 hover:border-primary/40"
          >
            <span className="grid size-8 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
              {toast.sujet === 'message' ? <Bulle /> : <Cloche className="size-4" />}
            </span>
            <span className="min-w-0">
              <span className="block text-sm font-medium">{toast.titre}</span>
              {toast.texte && <span className="line-clamp-2 block text-xs text-base-content/70">{toast.texte}</span>}
            </span>
          </button>
        ))}
      </div>
    </ToastsContexte.Provider>
  )
}
