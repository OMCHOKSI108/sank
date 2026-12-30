export type ProviderId =
  | 'notion'
  | 'slack'
  | 'outlook'
  | 'clickup'
  | 'google_chat'
  | 'google_workspace'
  | 'discord';

export type UiState = 'not_connected' | 'connecting' | 'connected' | 'failed' | 'expired';

export interface PlatformItem {
  id: ProviderId;
  name: string;
  permission: 'Read & Post' | 'Read & Write';
  description: string;
}

export interface PlatformGroup {
  category: string;
  items: PlatformItem[];
}

export const PLATFORM_GROUPS: PlatformGroup[] = [
  {
    category: 'Communication',
    items: [
      {
        id: 'slack',
        name: 'Slack',
        permission: 'Read & Post',
        description: 'Reads channels & threads · Posts AI replies and workflow updates',
      },
      {
        id: 'google_chat',
        name: 'Google Chat',
        permission: 'Read & Post',
        description: 'Reads spaces & messages · Sends summaries and task alerts',
      },
      {
        id: 'discord',
        name: 'Discord',
        permission: 'Read & Post',
        description: 'Reads server channels & threads · Posts AI responses and announcements',
      },
    ],
  },
  {
    category: 'Email & Calendar',
    items: [
      {
        id: 'google_workspace',
        name: 'Google Workspace',
        permission: 'Read & Post',
        description: 'Reads Gmail, Drive & Calendar · Drafts emails and creates events',
      },
      {
        id: 'outlook',
        name: 'Outlook',
        permission: 'Read & Post',
        description: 'Reads mail & calendar events · Sends replies and schedules invites',
      },
    ],
  },
  {
    category: 'Docs & Tasks',
    items: [
      {
        id: 'notion',
        name: 'Notion',
        permission: 'Read & Write',
        description: 'Reads pages & databases · Creates and updates docs with AI output',
      },
      {
        id: 'clickup',
        name: 'ClickUp',
        permission: 'Read & Write',
        description: 'Reads tasks, lists & comments · Creates tasks and posts status updates',
      },
    ],
  },
];

export const ALL_PLATFORMS = PLATFORM_GROUPS.flatMap((g) => g.items);
export const TOTAL_PLATFORMS = ALL_PLATFORMS.length;
