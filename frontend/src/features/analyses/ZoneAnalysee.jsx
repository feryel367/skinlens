import { useState } from 'react'
import { useFichier } from '../auth/useFichier'

/** La carte, étirée sur la photo comme l'entrée carrée du modèle : elle retombe au bon endroit.
 *  Deux couches du même masque renforcent la zone (alpha 0,7 → 0,9) sans toucher au reste. */
function masque(source) {
  const image = `url(${source}), url(${source})`
  return { maskImage: image, maskSize: '100% 100%', WebkitMaskImage: image, WebkitMaskSize: '100% 100%' }
}

/** Un projecteur, pas une carte de chaleur rouge : le reste s'assombrit, la zone regardée reste
 *  éclairée. On montre où le modèle a regardé sans inquiéter. */
function Halo({ id }) {
  const photo = useFichier(`/analyses/${id}/image/`)
  const zone = useFichier(`/analyses/${id}/zone/`)

  if (photo.echec) return <p className="text-sm text-base-content/70">Image indisponible.</p>
  if (!photo.source) return <span className="loading loading-ring" />

  return (
    <figure className="max-w-xs">
      <div className="relative overflow-hidden rounded-box">
        <img src={photo.source} alt="Votre photo, zone analysée en surbrillance" className="block h-auto w-full" />
        {zone.source && (
          <>
            <div aria-hidden="true" className="absolute inset-0 bg-black/65" />
            <img src={photo.source} alt="" className="absolute inset-0 size-full" style={masque(zone.source)} />
          </>
        )}
      </div>
      <figcaption className="mt-1.5 text-xs text-base-content/70">
        {zone.echec
          ? 'Zone indisponible pour cette image.'
          : 'Zone éclairée : là où le modèle s’est appuyé. Elle n’indique pas la gravité.'}
      </figcaption>
    </figure>
  )
}

export default function ZoneAnalysee({ id }) {
  const [ouverte, setOuverte] = useState(false)
  return (
    <details className="mt-1 text-sm" onToggle={(e) => setOuverte(e.currentTarget.open)}>
      <summary className="cursor-pointer text-base-content/70">Où le modèle a regardé</summary>
      <div className="mt-2">{ouverte && <Halo id={id} />}</div>
    </details>
  )
}
