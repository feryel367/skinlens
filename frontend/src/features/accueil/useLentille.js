import { useEffect, useRef } from 'react'

const GROSSISSEMENT = 1.7
const INERTIE = 0.14

/** Position de la lésion à l'écran : mêmes calculs que `background: 67% 50% / cover`. */
function positionLesion() {
  const echelle = Math.max(innerWidth / 1600, innerHeight / 1000)
  return {
    x: (innerWidth - 1600 * echelle) * 0.67 + 1040 * echelle,
    y: (innerHeight - 1000 * echelle) * 0.5 + 470 * echelle,
  }
}

/** Déplace la lentille par `transform` seulement, et arrête la boucle à l'arrivée. */
export function useLentille() {
  const lentille = useRef(null)
  const vue = useRef(null)

  useEffect(() => {
    const sansAnimation = matchMedia('(prefers-reduced-motion: reduce)').matches
    const cible = positionLesion()
    const position = { ...cible }
    let rayon = lentille.current.offsetWidth / 2
    let image = null

    const appliquer = () => {
      const { x, y } = position
      lentille.current.style.transform = `translate3d(${x - rayon}px, ${y - rayon}px, 0)`
      vue.current.style.transform =
        `translate3d(${rayon - x * GROSSISSEMENT}px, ${rayon - y * GROSSISSEMENT}px, 0)`
    }

    const animer = () => {
      position.x += (cible.x - position.x) * INERTIE
      position.y += (cible.y - position.y) * INERTIE
      appliquer()
      const arrivee = Math.hypot(cible.x - position.x, cible.y - position.y) < 0.4
      image = arrivee ? null : requestAnimationFrame(animer)
    }

    const suivre = (evenement) => {
      cible.x = evenement.clientX
      cible.y = evenement.clientY
      if (sansAnimation) {
        Object.assign(position, cible)
        appliquer()
      } else {
        image ??= requestAnimationFrame(animer)
      }
    }

    const redimensionner = () => {
      rayon = lentille.current.offsetWidth / 2
      appliquer()
    }

    appliquer()
    addEventListener('pointermove', suivre, { passive: true })
    addEventListener('resize', redimensionner)
    return () => {
      removeEventListener('pointermove', suivre)
      removeEventListener('resize', redimensionner)
      if (image) cancelAnimationFrame(image)
    }
  }, [])

  return { lentille, vue }
}
