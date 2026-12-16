import { aujourdhui } from '../../shared/format'
import { useSoumission } from '../../shared/hooks/useAction'
import Champ from '../../shared/ui/Champ'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { LOCALISATIONS } from './localisations'

export default function FormulaireLesion({ lesion, envoyer, libelle }) {
  const { erreurs, enCours, soumettre } = useSoumission((corps) =>
    // Champ date vide : l'API attend null, pas une chaîne vide.
    envoyer({ ...corps, date_apparition: corps.date_apparition || null }),
  )

  return (
    <form onSubmit={soumettre} className="max-w-lg space-y-5">
      <Champ
        as="select"
        nom="localisation"
        libelle="Localisation"
        defaultValue={lesion?.localisation ?? ''}
        erreurs={erreurs}
      >
        <option value="" disabled>
          Choisir
        </option>
        {Object.entries(LOCALISATIONS).map(([valeur, nom]) => (
          <option key={valeur} value={valeur}>
            {nom}
          </option>
        ))}
      </Champ>
      <Champ
        nom="date_apparition"
        libelle="Date d'apparition (facultative)"
        type="date"
        required={false}
        max={aujourdhui()}
        defaultValue={lesion?.date_apparition ?? ''}
        erreurs={erreurs}
      />
      <Champ
        as="textarea"
        nom="description"
        libelle="Description (facultative)"
        required={false}
        maxLength={1000}
        defaultValue={lesion?.description ?? ''}
        erreurs={erreurs}
      />
      <ErreurFormulaire erreurs={erreurs} />
      <button type="submit" disabled={enCours} className="btn btn-primary">
        {libelle}
      </button>
    </form>
  )
}
