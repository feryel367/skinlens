import { pourcent } from '../../shared/format'

export default function PredictionCourte({ analyse }) {
  if (!analyse.resultat) return <span className="text-base-content/70">En attente du modèle</span>
  const { classe, score } = analyse.resultat
  return (
    <span>
      {classe.libelle} <span className="tabular-nums text-base-content/70">{pourcent(score)}</span>
      {analyse.image_atypique ? (
        <span className="badge badge-outline badge-sm ml-2" title="Le modèle ne reconnaît pas cette image : à vérifier en priorité">
          Image atypique
        </span>
      ) : (
        analyse.est_incertaine && <span className="badge badge-warning badge-sm ml-2">Incertain</span>
      )}
      {analyse.affectee_a === 'moi' && <span className="badge badge-primary badge-sm ml-2">À vous</span>}
    </span>
  )
}
