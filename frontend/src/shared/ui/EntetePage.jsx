export default function EntetePage({ titre, sousTitre, children }) {
  return (
    <header className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <title>{`${titre} · SkinLens`}</title>
      <div>
        <h1 className="text-xl font-semibold">{titre}</h1>
        {sousTitre && <p className="mt-0.5 text-sm text-base-content/70">{sousTitre}</p>}
      </div>
      {children}
    </header>
  )
}
