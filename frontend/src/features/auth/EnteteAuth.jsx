import { Link } from 'react-router'

export default function EnteteAuth({ titre, question, lien, vers }) {
  return (
    <header className="mb-8">
      <title>{`${titre} · SkinLens`}</title>
      <h1 className="font-titre text-4xl font-medium tracking-tight">{titre}</h1>
      <p className="mt-2 text-base-content/70" style={{ '--rang': 1 }}>
        {question}{' '}
        <Link to={vers} viewTransition className="link link-primary">
          {lien}
        </Link>
      </p>
    </header>
  )
}
