import { useEffect, useRef, useState } from 'react'
import { ErreurApi } from '../../shared/api/client'
import { useSoumission } from '../../shared/hooks/useAction'
import Champ from '../../shared/ui/Champ'
import ErreurFormulaire from '../../shared/ui/ErreurFormulaire'
import { Appareil } from '../../shared/ui/icones'
import { useApi } from '../auth/useApi'
import GuidePhoto from './GuidePhoto'

const TAILLE_MAX = 10 * 1024 * 1024

export default function FormulaireImage({ lesionId, onEnvoye }) {
  const appeler = useApi()
  const [apercu, setApercu] = useState(null)
  const [guide, setGuide] = useState(false)
  const champImage = useRef(null)
  const champType = useRef(null)
  const { erreurs, enCours, soumettre } = useSoumission(async ({ image }, corps) => {
    if (image.size > TAILLE_MAX) throw new ErreurApi(400, { image: ["L'image dépasse 10 Mo."] })
    await appeler(`/lesions/${lesionId}/analyses/`, { methode: 'POST', corps })
    onEnvoye()
  })

  useEffect(() => () => apercu && URL.revokeObjectURL(apercu), [apercu])

  const choisir = (evenement) => {
    const fichier = evenement.target.files[0]
    setApercu(fichier ? URL.createObjectURL(fichier) : null)
  }

  // La photo de la caméra guidée prend la place d'un fichier choisi : le formulaire reste le même.
  const photoGuidee = (fichier) => {
    const transfert = new DataTransfer()
    transfert.items.add(fichier)
    champImage.current.files = transfert.files
    champType.current.value = 'smartphone'
    setApercu(URL.createObjectURL(fichier))
    setGuide(false)
  }

  return (
    <form onSubmit={soumettre} className="max-w-lg space-y-5">
      {apercu && (
        // Le navigateur ne sait pas afficher le HEIC : pas d'aperçu, le serveur le convertira.
        <img
          src={apercu}
          alt="Aperçu de l'image choisie"
          onError={() => setApercu(null)}
          className="vignette vignette-grande"
        />
      )}
      {guide ? (
        <GuidePhoto onPhoto={photoGuidee} onFermer={() => setGuide(false)} />
      ) : (
        <button type="button" onClick={() => setGuide(true)} className="btn btn-outline btn-sm gap-1.5">
          <Appareil /> Prendre la photo avec le guide
        </button>
      )}
      <Champ
        ref={champImage}
        nom="image"
        libelle="Photo (JPEG, PNG, HEIC ou WebP, 10 Mo maximum)"
        type="file"
        accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif"
        onChange={choisir}
        erreurs={erreurs}
      />
      <Champ ref={champType} as="select" nom="type_image" libelle="Type d'image" defaultValue="" erreurs={erreurs}>
        <option value="" disabled>
          Choisir
        </option>
        <option value="smartphone">Photo de smartphone</option>
        <option value="dermoscopique">Image dermoscopique</option>
      </Champ>
      <ErreurFormulaire erreurs={erreurs} />
      <button type="submit" disabled={enCours} className="btn btn-primary">
        {enCours ? <span aria-label="Envoi en cours" className="loading loading-spinner loading-sm" /> : 'Envoyer'}
      </button>
    </form>
  )
}
