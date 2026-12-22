export type MenuKey = 'product' | 'customers' | 'solutions' | 'resources' | 'company';

export const NAV_KEYS: { key: MenuKey; label: string }[] = [
  { key: 'product', label: 'Product' },
  { key: 'customers', label: 'Customers' },
  { key: 'solutions', label: 'Solutions' },
  { key: 'resources', label: 'Resources' },
  { key: 'company', label: 'Company' },
];
