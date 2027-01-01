'use client';

import { BrandIcon } from './BrandIcon';
import { STARTER_CARDS } from './chatMappers';
import styles from '../chat.module.css';

interface EmptyChatHeroProps {
  onPick: (prompt: string) => void;
}

export default function EmptyChatHero({ onPick }: EmptyChatHeroProps) {
  return (
    <div className={styles.emptyHero}>
      <h1 data-ui-font="serif">Ask Sank</h1>
      <p className={styles.emptySub}>
        Search, verify citations, and draft approved updates across your connected tools.
      </p>
      <div className={styles.starterGrid}>
        {STARTER_CARDS.map((c) => (
          <button
            key={c.prompt}
            type="button"
            className={styles.starterCard}
            onClick={() => onPick(c.prompt)}
          >
            <div className={styles.starterIcons}>
              {c.providers.map((p) => (
                <BrandIcon key={p} provider={p} size={15} />
              ))}
              <span className={styles.starterTag}>{c.label}</span>
            </div>
            <span className={styles.starterPrompt}>{c.prompt}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
