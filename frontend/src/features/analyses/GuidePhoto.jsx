import { useEffect, useRef, useState } from 'react'
import { cadrage, conseil, gris, luminosite, nettete, partDePeau, RAYON_CERCLE } from './qualitePhoto'

const PERIODE_MS = 400
const COTE_PEAU = 64
const CARRE = (cadrage(1000, 1000).cote / 1000) * 100 // en % du petit côté, comme le cercle

/** Petit signal quand la photo devient bonne : vibration sur téléphone, sinon un bip court. */
function signaler() {
  if (navigator.vibrate?.(80)) return
  const Contexte = window.AudioContext ?? window.webkitAudioContext
  if (!Contexte) return
  const audio = new Contexte()
  const son = audio.createOscillator()
  const volume = audio.createGain()
  son.frequency.value = 880
  volume.gain.value = 0.05
  son.connect(volume).connect(audio.destination)
  son.start()
  son.stop(audio.currentTime + 0.12)
  son.onended = () => audio.close()
}

/** Mesure le carré qui sera envoyé, comme le serveur : à 1024 px de côté, fenêtre de 512 px. */
function mesurerVideo(video, toile) {
  const { x, y, cote } = cadrage(video.videoWidth, video.videoHeight)
  const ctx = toile.getContext('2d', { willReadFrequently: true })

  const fenetre = cote >= 1024 ? 512 : Math.min(512, cote)
  const source = cote >= 1024 ? cote / 2 : fenetre
  toile.width = toile.height = fenetre
  ctx.drawImage(video, x + (cote - source) / 2, y + (cote - source) / 2, source, source, 0, 0, fenetre, fenetre)
  const niveaux = gris(ctx.getImageData(0, 0, fenetre, fenetre).data)

  toile.width = toile.height = COTE_PEAU
  ctx.drawImage(video, x, y, cote, cote, 0, 0, COTE_PEAU, COTE_PEAU)
  const peau = partDePeau(ctx.getImageData(0, 0, COTE_PEAU, COTE_PEAU).data)

  return { luminosite: luminosite(niveaux), nettete: nettete(niveaux, fenetre), peau, cote }
}

export default function GuidePhoto({ onPhoto, onFermer }) {
  const video = useRef(null)
  const toile = useRef(null)
  const [etat, setEtat] = useState({ pret: false, message: 'Ouverture de la caméra…' })
  const [indisponible, setIndisponible] = useState(() => !navigator.mediaDevices?.getUserMedia)

  useEffect(() => {
    if (!navigator.mediaDevices?.getUserMedia) return
    let flux
    let minuteur
    let precedent = false
    navigator.mediaDevices
      .getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } } })
      .then((ouvert) => {
        flux = ouvert
        video.current.srcObject = ouvert
        minuteur = setInterval(() => {
          if (!video.current?.videoWidth) return
          const suivant = conseil(mesurerVideo(video.current, toile.current))
          if (suivant.pret && !precedent) signaler()
          precedent = suivant.pret
          setEtat(suivant)
        }, PERIODE_MS)
      })
      .catch(() => setIndisponible(true))
    return () => {
      clearInterval(minuteur)
      flux?.getTracks().forEach((piste) => piste.stop())
    }
  }, [])

  const capturer = () => {
    const v = video.current
    const t = toile.current
    // Recadrage automatique : seul le carré autour du cercle part, la lésion y paraît en grand.
    const { x, y, cote } = cadrage(v.videoWidth, v.videoHeight)
    t.width = t.height = cote
    t.getContext('2d').drawImage(v, x, y, cote, cote, 0, 0, cote, cote)
    t.toBlob((blob) => onPhoto(new File([blob], 'photo-guidee.jpg', { type: 'image/jpeg' })), 'image/jpeg', 0.92)
  }

  if (indisponible) {
    return (
      <div role="alert" className="rounded-box border border-base-300 p-4 text-sm">
        Caméra indisponible : choisissez une photo depuis vos fichiers.
        <button type="button" onClick={onFermer} className="btn btn-ghost btn-sm ml-2">
          Fermer
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-box bg-base-300">
        <video ref={video} autoPlay playsInline muted className="block w-full" aria-label="Caméra" />
        <svg viewBox="0 0 100 100" preserveAspectRatio="xMidYMid meet" className="pointer-events-none absolute inset-0 size-full" aria-hidden="true">
          {/* Le carré qui sera envoyé : ce qui dépasse est coupé automatiquement. */}
          <rect x={50 - CARRE / 2} y={50 - CARRE / 2} width={CARRE} height={CARRE} rx="2" fill="none" strokeWidth="0.4" className="stroke-base-100/60" />
          <circle
            cx="50"
            cy="50"
            r={RAYON_CERCLE * 100}
            fill="none"
            strokeWidth="0.8"
            strokeDasharray={etat.pret ? 'none' : '3 2'}
            className={etat.pret ? 'stroke-success' : 'stroke-base-100'}
          />
        </svg>
      </div>
      <p className="text-xs text-base-content/70">Seul le carré est envoyé : la lésion y apparaît en grand pour le modèle.</p>
      <p role="status" aria-live="polite" className={`text-sm font-medium ${etat.pret ? 'text-success' : ''}`}>
        {etat.message}
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={capturer}
          disabled={etat.bloque}
          className={`btn btn-sm ${etat.pret ? 'btn-primary' : 'btn-outline'}`}
        >
          Prendre la photo
        </button>
        <button type="button" onClick={onFermer} className="btn btn-ghost btn-sm">
          Fermer
        </button>
      </div>
      <canvas ref={toile} hidden />
    </div>
  )
}
