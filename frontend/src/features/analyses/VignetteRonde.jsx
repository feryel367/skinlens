import { useFichier } from '../auth/useFichier'

/** Miniature ronde d'une image protégée, cerclée comme la lentille de SkinLens. */
export default function VignetteRonde({ chemin, alt, className = 'size-28' }) {
  const { source } = useFichier(chemin)
  return (
    <span className={`block overflow-hidden rounded-full bg-neutral-content/10 ring-4 ring-neutral-content/15 ${className}`}>
      {source && <img src={source} alt={alt} className="estompe size-full object-cover" />}
    </span>
  )
}
