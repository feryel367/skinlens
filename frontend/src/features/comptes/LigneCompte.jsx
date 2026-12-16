import { useAction } from '../../shared/hooks/useAction'
import BoutonConfirmation from '../../shared/ui/BoutonConfirmation'
import { useApi } from '../auth/useApi'

const ROLES = { patient: 'Patient', praticien: 'Praticien', admin: 'Administrateur' }

export default function LigneCompte({ compte, estMoi, onChange }) {
  const appeler = useApi()
  const bascule = useAction(async () => {
    await appeler(`/comptes/${compte.id}/`, {
      methode: 'PATCH',
      corps: { is_active: !compte.is_active },
    })
    onChange()
  })
  const nom = `${compte.first_name} ${compte.last_name}`.trim() || '—'

  return (
    <tr>
      <td>{nom}</td>
      <td>{compte.email}</td>
      <td>{ROLES[compte.role]}</td>
      <td>
        <span className={`badge badge-outline ${compte.is_active ? 'badge-success' : 'badge-error'}`}>
          {compte.is_active ? 'Actif' : 'Désactivé'}
        </span>
      </td>
      <td className="text-right">
        {!estMoi && compte.is_active && (
          <BoutonConfirmation
            libelle="Désactiver"
            question={`Désactiver le compte ${compte.email} ?`}
            onConfirmer={bascule.executer}
            disabled={bascule.enCours}
            className="btn btn-ghost btn-sm text-error"
          />
        )}
        {!estMoi && !compte.is_active && (
          <button onClick={bascule.executer} disabled={bascule.enCours} className="btn btn-ghost btn-sm">
            Réactiver
          </button>
        )}
      </td>
    </tr>
  )
}
