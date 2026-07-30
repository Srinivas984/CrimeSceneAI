export function SectionHeader({ eyebrow, title, description }) {
  return <div className="max-w-xl">
    <p className="technical-label text-system">{eyebrow}</p>
    <h2 className="mt-5 text-3xl font-semibold tracking-tight text-ink md:text-4xl">{title}</h2>
    {description && <p className="mt-5 text-base leading-7 text-muted">{description}</p>}
  </div>
}
