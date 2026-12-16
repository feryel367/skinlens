import { useFichier } from '../auth/useFichier'

/** Image servie par l'API avec le jeton : chargement, échec et légende gérés au même endroit. */
export default function ImageProtegee({ chemin, legende, rendu = 'pixels', carre = true }) {
  const { source, echec } = useFichier(chemin)
  return (
    <figure>
      {source ? (
        <img
          src={source}
          alt={legende}
          className={`w-full rounded-box ${carre ? 'aspect-square object-cover' : ''} ${rendu === 'net' ? '[image-rendering:pixelated]' : ''}`}
        />
      ) : (
        <div className={`grid place-items-center rounded-box bg-base-200 text-sm text-base-content/70 ${carre ? 'aspect-square' : 'aspect-[2/1]'}`}>
          {echec ? 'Image indisponible' : <span className="loading loading-ring" />}
        </div>
      )}
      <figcaption className="mt-1.5 text-xs text-base-content/70">{legende}</figcaption>
    </figure>
  )
}
