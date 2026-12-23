'use client';

import { useState } from 'react';

const CATEGORIES = [
  'Apps',
  'Projects',
  'Personal',
  'Certified',
  'Tasks',
  'Exec',
  'Scheduling',
  'Software',
  'Meetings',
  'Intelligence',
  'Research',
  'Updates',
  'Writing',
  'C-Suite',
  'Teams',
  'Design',
];

export default function CategoryPills() {
  const [active, setActive] = useState('Apps');

  return (
    <div className="dash-pills-bar">
      <div className="dash-pills-row">
        {CATEGORIES.map((label) => (
          <button
            type="button"
            key={label}
            className={`dash-pill${active === label ? ' is-active' : ''}`}
            onClick={() => setActive(label)}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="dash-pills-fade" />
    </div>
  );
}
