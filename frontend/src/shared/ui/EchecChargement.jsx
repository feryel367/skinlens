export default function EchecChargement({ erreur, onReessayer }) {
  if (erreur?.status === 404) {
    return (
      <p role="alert" className="grid min-h-[60dvh] place-items-center text-base-content/80">
        Cet élément est introuvable.
      </p>
    )
  }
  return (
    <div role="alert" className="grid min-h-[60dvh] place-content-center justify-items-center gap-4 p-6">
      <p className="text-base-content/80">Impossible de charger cette page.</p>
      <button onClick={onReessayer} className="btn btn-primary">
        Réessayer
      </button>
    </div>
  )
}
