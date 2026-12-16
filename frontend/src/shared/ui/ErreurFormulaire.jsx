export default function ErreurFormulaire({ erreurs }) {
  if (!erreurs.detail) return null
  return (
    <p role="alert" className="text-sm text-error">
      {erreurs.detail}
    </p>
  )
}
