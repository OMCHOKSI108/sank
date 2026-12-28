'use client';

import Link from 'next/link';
import { useAuthUser } from '@/hooks/useAuthUser';

type Props = {
  href?: string;
  className?: string;
  children: React.ReactNode;
  dataEvent?: string;
  id?: string;
};

export default function DemoCtaIfLoggedOut({
  href = '/get-a-demo',
  className,
  children,
  dataEvent,
  id,
}: Props) {
  const { isLoggedIn, hasToken } = useAuthUser();
  if (isLoggedIn || hasToken) return null;

  return (
    <Link id={id} href={href} className={className} data-event={dataEvent}>
      {children}
    </Link>
  );
}
