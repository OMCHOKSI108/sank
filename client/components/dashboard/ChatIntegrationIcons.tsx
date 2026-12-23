import { ClickUpIcon, DiscordIcon, GmailIcon, GoogleChatIcon, SlackIcon } from '@/components/icons/BrandIcons';

export default function ChatIntegrationIcons() {
  return (
    <div className="dash-integration-icons">
      <span>Connects with</span>
      <GmailIcon size={18} />
      <ClickUpIcon size={18} />
      <GoogleChatIcon size={18} />
      <DiscordIcon size={18} />
      <SlackIcon size={18} />
    </div>
  );
}
