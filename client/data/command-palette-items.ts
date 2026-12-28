import type { LucideIcon } from 'lucide-react';
import {
  BookOpen,
  Bot,
  Briefcase,
  Building2,
  Calendar,
  Code2,
  Cpu,
  Database,
  FileText,
  Gauge,
  Globe,
  GraduationCap,
  Handshake,
  Heart,
  HelpCircle,
  Landmark,
  Layers,
  Library,
  Lock,
  MessageSquare,
  Network,
  Newspaper,
  Plug,
  Route,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Stethoscope,
  Users,
  Video,
  Workflow,
} from 'lucide-react';

export interface CommandPaletteItem {
  title: string;
  href: string;
  icon: LucideIcon;
  external?: boolean;
  keywords?: string[];
}

export interface CommandPaletteGroup {
  heading: string;
  items: CommandPaletteItem[];
}

const AI_SUMMARY_PROMPT = encodeURIComponent(
  "As an Enterprise Developer, I want to know how Sank's Work AI platform can help me build secure and knowledgeable AI applications using my company's data. Summarize the highlights from Sank's platform overview and developer architecture."
);

export const COMMAND_PALETTE_GROUPS: CommandPaletteGroup[] = [
  {
    heading: 'Platform',
    items: [
      { title: 'Sank Enterprise Context', href: '/platform/enterprise-context', icon: Database },
      { title: 'Sank Intelligence', href: '/platform/intelligence', icon: Cpu },
      { title: 'Connectors & actions', href: '/platform/connectors', icon: Plug },
      { title: 'APIs', href: '/platform/api', icon: Code2 },
      { title: 'API lookbook', href: '/platform/api/lookbook', icon: Layers },
      { title: 'Auto routing', href: '/platform/auto-routing', icon: Route },
      { title: 'Model hub', href: '/platform/model-hub', icon: Sparkles },
      { title: 'AI gateway', href: '/platform/ai-gateway', icon: Network },
    ],
  },
  {
    heading: 'Security',
    items: [
      { title: 'Sank Protect', href: '/platform/security', icon: ShieldCheck },
      { title: 'Agent governance', href: '/ai-agents/agent-governance', icon: Lock },
      { title: 'Usage controls', href: '/platform/cost-controls', icon: Gauge },
    ],
  },
  {
    heading: 'Product',
    items: [
      { title: 'Sank Assistant', href: '/ai-assistant', icon: MessageSquare },
      { title: 'Sank Agents & Builder', href: '/ai-agents', icon: Bot },
      { title: 'Agent builder', href: '/ai-agents/agent-builder', icon: Workflow },
      { title: 'Agent orchestration', href: '/ai-agents/agent-orchestration', icon: Network },
      { title: 'Agent library', href: '/ai-agents/agent-library', icon: Library },
    ],
  },
  {
    heading: 'Solutions',
    items: [
      { title: 'All Teams', href: '/solutions/all-teams', icon: Users },
      { title: 'Engineering', href: '/solutions/departments/engineering', icon: Code2 },
      { title: 'Customer Service', href: '/solutions/departments/customer-service', icon: Heart },
      { title: 'Sales', href: '/solutions/departments/sales', icon: Briefcase },
      { title: 'Retail', href: '/solutions/industries/retail', icon: ShoppingBag },
      { title: 'Financial Services', href: '/solutions/industries/financial-services', icon: Landmark },
      { title: 'Healthcare', href: '/solutions/industries/healthcare', icon: Stethoscope },
    ],
  },
  {
    heading: 'Customers',
    items: [
      { title: 'Booking.com', href: '/resources/customer-stories/booking-com', icon: Building2 },
      { title: 'Zillow', href: '/resources/customer-stories/zillow', icon: Building2 },
      { title: 'TIME', href: '/resources/customer-stories/time', icon: Newspaper },
      { title: 'Ericsson', href: '/resources/customer-stories/ericsson', icon: Globe },
    ],
  },
  {
    heading: 'Resources',
    items: [
      { title: 'Guides', href: '/resources/guides', icon: BookOpen },
      { title: 'Blog', href: '/blog', icon: Newspaper },
      { title: 'Webinars', href: '/webinars', icon: Video },
      { title: 'Token Economy Whitepaper', href: '/resources/guides/token-economy-enterprise-ai', icon: FileText },
      { title: 'Help Center', href: '/help', icon: HelpCircle },
      { title: 'Developers', href: '/developers', icon: Code2 },
    ],
  },
  {
    heading: 'Company',
    items: [
      { title: 'About us', href: '/about', icon: Building2 },
      { title: 'Careers', href: '/careers', icon: GraduationCap },
      { title: 'Sank:GO 2026', href: '/events/sank-go-2026', icon: Calendar },
      { title: 'Get a demo', href: '/get-a-demo', icon: Handshake },
    ],
  },
  {
    heading: 'Ask AI',
    items: [
      { title: 'Ask ChatGPT about Sank', href: `https://chatgpt.com/?prompt=${AI_SUMMARY_PROMPT}`, icon: Sparkles, external: true },
      { title: 'Ask Claude about Sank', href: `https://claude.ai/new?q=${AI_SUMMARY_PROMPT}`, icon: Sparkles, external: true },
      { title: 'Ask Perplexity about Sank', href: `https://www.perplexity.ai/search?q=${AI_SUMMARY_PROMPT}`, icon: Sparkles, external: true },
      { title: 'Ask Grok about Sank', href: `https://grok.com/?q=${AI_SUMMARY_PROMPT}`, icon: Sparkles, external: true },
    ],
  },
];
