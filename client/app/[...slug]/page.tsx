import { Suspense } from 'react';
import Link from 'next/link';
import DemoCtaIfLoggedOut from '@/components/DemoCtaIfLoggedOut';

function formatTitle(segments: string[]) {
  const joined = segments[segments.length - 1] || 'Page';
  return joined
    .split('-')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

export async function generateStaticParams() {
  return [
    { slug: ['platform'] },
    { slug: ['platform', 'security'] },
    { slug: ['ai-assistant'] },
    { slug: ['ai-agents'] },
    { slug: ['resources', 'customer-stories'] },
    { slug: ['about'] },
    { slug: ['jp'] },
    { slug: ['fr'] },
  ];
}

async function SubpageContent({ params }: { params: Promise<{ slug: string[] }> }) {
  const { slug } = await params;
  const routePath = `/${slug.join('/')}`;
  const title = formatTitle(slug);

  return (
    <main className="sank-subpage-shell">
      <div className="sank-subpage-card">
        <p
          style={{
            fontSize: '0.8rem',
            fontWeight: 600,
            letterSpacing: '0.06em',
            textTransform: 'uppercase',
            color: '#000000',
            marginBottom: '0.5rem',
          }}
        >
          Sank Enterprise AI • Route Preview ({routePath})
        </p>
        <h1 style={{ fontSize: '2.25rem', lineHeight: 1.15, fontWeight: 500, marginBottom: '0.75rem', color: '#000' }}>
          {title}
        </h1>
        <p style={{ fontSize: '1rem', lineHeight: 1.6, color: '#555', maxWidth: '42rem' }}>
          This secondary route was referenced by navigation or content links on the homepage. Only the homepage HTML was
          supplied in the source files, so secondary pages render this local Next.js preview stub.
        </p>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', marginTop: '1.75rem' }}>
          <Link href="/" className="button-24 is-black w-button">
            Back to Homepage
          </Link>
          <Link href="/#solution" className="button-24 is-secondary w-button">
            Explore Solution
          </Link>
          <Link href="/#industries" className="button-24 is-secondary w-button">
            Browse Industries
          </Link>
          <DemoCtaIfLoggedOut href="/get-a-demo" className="button-24 w-button">
            Get a demo
          </DemoCtaIfLoggedOut>
        </div>
      </div>
    </main>
  );
}

export default function CatchAllPage({ params }: { params: Promise<{ slug: string[] }> }) {
  return (
    <Suspense fallback={<main className="sank-subpage-shell" />}>
      <SubpageContent params={params} />
    </Suspense>
  );
}
