/** Bloc d'écran avec en-tête. `plein` : le contenu (un tableau) va jusqu'aux bords. */
export default function Panneau({ titre, action, plein = false, className = '', rang = 0, children }) {
  return (
    <section
      className={`apparait min-w-0 rounded-box border border-base-300 bg-base-100 shadow-sm shadow-neutral/5 ${className}`}
      style={{ '--rang': rang }}
    >
      <header className="flex min-h-11 items-center justify-between gap-3 border-b border-base-300 px-4 py-2">
        <h2 className="border-l-2 border-primary pl-2 text-sm font-semibold">{titre}</h2>
        {action}
      </header>
      <div className={plein ? 'overflow-x-auto' : 'p-4'}>{children}</div>
    </section>
  )
}
