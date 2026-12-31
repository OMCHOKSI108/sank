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
  permission: 'Read only' | 'Read & Post' | 'Read & Write';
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
        permission: 'Read only',
        description: 'Search messages and threads you can access in Slack.',
      },
      {
        id: 'google_chat',
        name: 'Google Chat',
        permission: 'Read only',
        description: 'Read recent messages from your Google Chat spaces.',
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
        permission: 'Read only',
        description: 'Select the apps Sank can read. Drive includes Docs, Sheets, Slides and Forms.',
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

export const GOOGLE_APPS = [
  ['gmail', 'Gmail', 'gmail.readonly'],
  ['drive', 'Drive', 'drive.readonly'],
  ['calendar', 'Calendar', 'calendar.events.readonly'],
  ['chat', 'Chat', 'chat.messages.readonly'],
  ['meet', 'Meet', 'meetings.space.readonly'],
  ['contacts', 'Contacts', 'contacts.readonly'],
  ['tasks', 'Tasks', 'tasks.readonly'],
  ['classroom', 'Classroom', 'classroom.courses.readonly'],
] as const;
