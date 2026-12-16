import { Alerte, Coche } from '../../shared/ui/icones'

function Statut({ ok }) {
  return ok ? (
    <span className="flex items-center gap-1 text-xs font-medium text-success">
      <Coche className="size-3.5" /> Conforme
    </span>
  ) : (
    <span className="flex items-center gap-1 text-xs font-medium text-error">
      <Alerte /> Hors seuil
    </span>
  )
}

/** RM3 : les mesures faites avant toute classification, face à leurs seuils. */
export default function ControleQualite({ qualite }) {
  const { nettete, nettete_min: min, luminosite, luminosite_min: bas, luminosite_max: haut } = qualite
  if (nettete == null) {
    return <p className="text-sm text-base-content/70">Mesures non enregistrées pour cette analyse (antérieure au Lab).</p>
  }
  const echelle = Math.max(min * 4, nettete * 1.1)

  return (
    <div className="space-y-5">
      <div>
        <div className="flex items-baseline justify-between">
          <p className="text-sm font-medium">Netteté</p>
          <Statut ok={nettete >= min} />
        </div>
        <p className="text-xs text-base-content/70">
          Variance du laplacien : {nettete.toFixed(0)} (minimum {min} pour une image {qualite.type_image})
        </p>
        <div className="relative mt-2 h-2 rounded-full bg-base-200">
          <div className="h-full rounded-full bg-primary" style={{ width: `${(nettete / echelle) * 100}%` }} />
          <span className="absolute -top-1 h-4 w-0.5 bg-base-content" style={{ left: `${(min / echelle) * 100}%` }} title={`Seuil ${min}`} />
        </div>
      </div>
      <div>
        <div className="flex items-baseline justify-between">
          <p className="text-sm font-medium">Luminosité</p>
          <Statut ok={luminosite >= bas && luminosite <= haut} />
        </div>
        <p className="text-xs text-base-content/70">
          Moyenne : {luminosite.toFixed(0)} sur 255 (plage acceptée {bas} à {haut})
        </p>
        <div className="relative mt-2 h-2 rounded-full bg-base-200">
          <div
            className="absolute inset-y-0 rounded-full bg-success/25"
            style={{ left: `${(bas / 255) * 100}%`, right: `${100 - (haut / 255) * 100}%` }}
          />
          <span className="absolute -top-1 h-4 w-1 -translate-x-1/2 rounded bg-primary" style={{ left: `${(luminosite / 255) * 100}%` }} />
        </div>
      </div>
      {qualite.part_peau != null && (
        <div>
          <div className="flex items-baseline justify-between">
            <p className="text-sm font-medium">Part de peau</p>
            <Statut ok={qualite.part_peau >= qualite.part_peau_min} />
          </div>
          <p className="text-xs text-base-content/70">
            {Math.round(qualite.part_peau * 100)} % des pixels du centre sont couleur peau (minimum{' '}
            {Math.round(qualite.part_peau_min * 100)} %, valable de la peau très claire à très foncée)
          </p>
          <div className="relative mt-2 h-2 rounded-full bg-base-200">
            <div className="h-full rounded-full bg-primary" style={{ width: `${qualite.part_peau * 100}%` }} />
            <span
              className="absolute -top-1 h-4 w-0.5 bg-base-content"
              style={{ left: `${qualite.part_peau_min * 100}%` }}
              title={`Seuil ${Math.round(qualite.part_peau_min * 100)} %`}
            />
          </div>
        </div>
      )}
      {qualite.image_atypique && (
        <p className="flex items-start gap-2 rounded-box border border-warning/60 bg-warning/10 p-3 text-sm">
          <Alerte className="mt-0.5 size-4 shrink-0" />
          Image atypique : le modèle ne la reconnaît pas (score d'énergie au-dessus du seuil). Elle a été gardée et marquée
          incertaine plutôt que rejetée : à vous de juger.
        </p>
      )}
    </div>
  )
}
