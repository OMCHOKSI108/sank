import Link from 'next/link';

const FOOTER_COLUMNS = [
  {
    heading: 'Product',
    links: [
      { label: 'Connectors & Actions', href: '/platform/connectors' },
      { label: 'APIs', href: '/platform/api' },
      { label: 'AI Gateway', href: '/platform/ai-gateway' },
      { label: 'Agent Builder', href: '/ai-agents/agent-builder' },
      { label: 'Usage controls', href: '/platform/cost-controls' },
    ],
  },
  {
    heading: 'Resources',
    links: [
      { label: 'Developers', href: '/developers' },
      { label: 'Guides', href: '/resources/guides' },
      { label: 'Help Center', href: '/help' },
      { label: 'Blog', href: '/blog' },
    ],
  },
  {
    heading: 'Company',
    links: [
      { label: 'About', href: '/about' },
      { label: 'Trust center', href: '/trust' },
      { label: 'Contact', href: '/contact' },
    ],
  },
  {
    heading: 'Legal',
    links: [
      { label: 'Privacy Policy', href: '/privacy' },
      { label: 'Terms of Service', href: '/website-terms' },
    ],
  },
] as const;

export default function FooterLinkColumns() {
  return (
    <>
      {FOOTER_COLUMNS.map((column, idx) => (
        <div
          key={column.heading}
          className={`footer26_column${idx === FOOTER_COLUMNS.length - 1 ? ' is-last-column' : ''}`}
        >
          <div className="footer26_group">
            <div className="footer26_group-heading">{column.heading}</div>
            <div className="footer26_link-list">
              {column.links.map((link) => (
                <Link key={link.href} href={link.href} className="footer26_link">
                  {link.label}
                </Link>
              ))}
            </div>
          </div>
        </div>
      ))}
    </>
  );
}
