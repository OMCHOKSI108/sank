'use client';

import { Lock } from 'lucide-react';
import { useRouter } from 'next/navigation';
import styles from './workspace.module.css';

export default function AdminOnlyNotice({ message }: { message?: string | null }) {
  const router = useRouter();
  return (
    <main className={styles.page}>
      <section className={styles.wideShell} aria-labelledby="admin-only-heading">
        <header className={styles.centeredHeader}>
          <span className={styles.panelIcon} aria-hidden="true">
            <Lock size={18} />
          </span>
          <h1 id="admin-only-heading">Workspace admin access required</h1>
          <p className={styles.lede}>
            {message || 'Only workspace admins can invite or manage team members.'}
          </p>
          <button
            type="button"
            className={styles.primaryBtn}
            onClick={() => router.replace('/dashboard')}
          >
            Back to dashboard
          </button>
        </header>
      </section>
    </main>
  );
}
