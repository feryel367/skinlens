import { useCompteur } from '../hooks/useMouvement'

// « 42 », « 42 % » ou « 3 h » : seul l'entier de tête défile, le reste suit tel quel.
const ENTIER_DE_TETE = /^(\d+)(?![\d.,])(.*)$/s

/** Un chiffre qui défile jusqu'à sa valeur ; tout autre texte s'affiche tel quel. */
export default function Compteur({ valeur }) {
  const morceaux = typeof valeur === 'number' ? [valeur, ''] : ENTIER_DE_TETE.exec(String(valeur ?? ''))?.slice(1)
  const cible = morceaux ? Number(morceaux[0]) : 0
  const affiche = useCompteur(cible)
  if (!morceaux) return valeur
  return (
    <span className="tabular-nums">
      {Math.round(affiche)}
      {morceaux[1]}
    </span>
  )
}
