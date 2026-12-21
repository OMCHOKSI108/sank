type FeatureCardProps = {
  eyebrow: string;
  title: string;
  description: string;
  accent: string;
};

export function FeatureCard({ eyebrow, title, description, accent }: FeatureCardProps) {
  return (
    <article className="feature-card group">
      <div className={`mb-12 h-1 w-12 rounded-full ${accent}`} />
      <p className="eyebrow">{eyebrow}</p>
      <h3 className="mt-4 text-2xl font-semibold tracking-[-0.04em]">{title}</h3>
      <p className="mt-4 max-w-sm leading-7 text-[var(--muted)]">{description}</p>
      <a href="#demo" className="mt-8 inline-flex items-center gap-2 text-sm font-semibold transition group-hover:gap-3">
        Explore capability <span aria-hidden="true">↗</span>
      </a>
    </article>
  );
}
