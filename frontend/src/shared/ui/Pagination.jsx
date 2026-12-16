const TAILLE_PAGE = 20

export default function Pagination({ page, total, onChange }) {
  const pages = Math.ceil(total / TAILLE_PAGE)
  if (pages <= 1) return null

  return (
    <nav aria-label="Pagination" className="join mt-6">
      <button
        className="btn join-item"
        disabled={page === 1}
        onClick={() => onChange(page - 1)}
        aria-label="Page précédente"
      >
        ‹
      </button>
      <span className="btn join-item pointer-events-none">
        {page} / {pages}
      </span>
      <button
        className="btn join-item"
        disabled={page === pages}
        onClick={() => onChange(page + 1)}
        aria-label="Page suivante"
      >
        ›
      </button>
    </nav>
  )
}
