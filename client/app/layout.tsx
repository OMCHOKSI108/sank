import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import localFont from 'next/font/local';
import CommandPalette from '@/components/CommandPalette';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import './styles/splide-core.css';
import './styles/webflow.css';
import './globals.css';
import './command-palette.css';

const ptSerif = localFont({
  src: [
    { path: '../public/fonts/google/pt-serif-400-normal.woff2', weight: '400', style: 'normal' },
    { path: '../public/fonts/google/pt-serif-400-italic.woff2', weight: '400', style: 'italic' },
    { path: '../public/fonts/google/pt-serif-700-normal.woff2', weight: '700', style: 'normal' },
    { path: '../public/fonts/google/pt-serif-700-italic.woff2', weight: '700', style: 'italic' },
  ],
  variable: '--font-pt-serif',
  display: 'swap',
});

const dmMono = localFont({
  src: [
    { path: '../public/fonts/google/dm-mono-300-normal.woff2', weight: '300', style: 'normal' },
    { path: '../public/fonts/google/dm-mono-300-italic.woff2', weight: '300', style: 'italic' },
    { path: '../public/fonts/google/dm-mono-400-normal.woff2', weight: '400', style: 'normal' },
    { path: '../public/fonts/google/dm-mono-400-italic.woff2', weight: '400', style: 'italic' },
    { path: '../public/fonts/google/dm-mono-500-normal.woff2', weight: '500', style: 'normal' },
    { path: '../public/fonts/google/dm-mono-500-italic.woff2', weight: '500', style: 'italic' },
  ],
  variable: '--font-dm-mono',
  display: 'swap',
});

const mPlus2 = localFont({
  src: [
    { path: '../public/fonts/google/m-plus-2-400-normal.woff2', weight: '400', style: 'normal' },
    { path: '../public/fonts/google/m-plus-2-500-normal.woff2', weight: '500', style: 'normal' },
    { path: '../public/fonts/google/m-plus-2-700-normal.woff2', weight: '700', style: 'normal' },
  ],
  variable: '--font-m-plus-2',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'Sank | Work AI & Enterprise Search for Everything You Need',
  description:
    'Discover Sank, the AI-powered work assistant transforming knowledge management. Boost efficiency with intelligent search and tailored workflows. Request a demo!',
  icons: {
    icon: '/icon.png',
    shortcut: '/icon.png',
    apple: '/apple-icon.png',
  },
  openGraph: {
    title: 'Sank | Work AI & Enterprise Search for Everything You Need',
    description:
      'Discover Sank, the AI-powered work assistant transforming knowledge management. Boost efficiency with intelligent search and tailored workflows. Request a demo!',
    type: 'website',
    siteName: 'Sank',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Sank | Work AI & Enterprise Search for Everything You Need',
    description:
      'Discover Sank, the AI-powered work assistant transforming knowledge management. Boost efficiency with intelligent search and tailored workflows.',
  },
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${ptSerif.variable} ${dmMono.variable} ${mPlus2.variable}`}
      suppressHydrationWarning
    >
      <body className="new-body">
        <div className="page-wrapper is-white-bg">
          <Navbar />
          {children}
          <Footer />
          <CommandPalette />
        </div>
      </body>
    </html>
  );
}
