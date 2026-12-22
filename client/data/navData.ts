export interface NavLinkItem {
  label: string;
  sublabel?: string;
  href: string;
  event: string;
  iconKey?: string;
  isChild?: boolean;
  hasIconSlot?: boolean;
}

export interface SearchIndexItem {
  title: string;
  category: string;
  description: string;
  href: string;
}

export const PRODUCT_LEFT_COLUMN_1: NavLinkItem[] = [
  {
    label: 'Sank Enterprise Context',
    sublabel: 'Ground AI in company context',
    href: '/platform/enterprise-context',
    event: 'nav25_product_enterprisecontext_click',
    iconKey: 'platform_enterprise_context',
  },
  {
    label: 'Connectors & actions',
    sublabel: 'Sank offers more than 275+ connectors',
    href: '/platform/connectors',
    event: 'nav25_product_connectors_click',
    iconKey: 'platform_connectors',
    isChild: true,
  },
  {
    label: 'APIs',
    sublabel: 'Build generative AI experiences',
    href: '/platform/api',
    event: 'nav25_product_apis_click',
    iconKey: 'platform_api',
  },
  {
    label: 'API lookbook',
    sublabel: 'Explore what you can build',
    href: '/platform/api/lookbook',
    event: 'nav25_product_api_lookbook_click',
    iconKey: 'platform_api_lookbook',
    isChild: true,
  },
  {
    label: 'Sank Protect',
    sublabel: 'Safely scale AI at work',
    href: '/platform/security',
    event: 'nav25_product_protect_click',
    iconKey: 'platform_security',
  },
];

export const PRODUCT_LEFT_COLUMN_2: NavLinkItem[] = [
  {
    label: 'Sank Intelligence',
    sublabel: 'Get more from every AI request',
    href: '/platform/intelligence',
    event: 'nav25_product_agentic-engine_click',
    iconKey: 'platform_intelligence',
  },
  {
    label: 'Auto routing',
    sublabel: 'Route work to the right model',
    href: '/platform/auto-routing',
    event: 'nav25_product_autoroute_click',
    iconKey: 'platform_auto_routing',
    isChild: true,
  },
  {
    label: 'Model hub',
    sublabel: 'Get access to the latest models',
    href: '/platform/model-hub',
    event: 'nav25_product_model-hub_click',
    iconKey: 'platform_model_hub',
    isChild: true,
  },
  {
    label: 'Usage controls',
    sublabel: 'Control AI usage and spend',
    href: '/platform/cost-controls',
    event: 'nav25_product_usagecontrols_click',
    iconKey: 'platform_cost_controls',
    isChild: true,
  },
  {
    label: 'AI gateway',
    sublabel: 'Govern every AI interaction',
    href: '/platform/ai-gateway',
    event: 'nav25_product_mcp-gateway_click',
    iconKey: 'platform_ai_gateway',
    isChild: true,
  },
];

export const PRODUCT_ASSISTANT_LINKS: NavLinkItem[] = [
  {
    label: 'Proactive AI',
    sublabel: 'Stay ahead of what matters',
    href: '/ai-assistant/proactive-ai',
    event: 'nav25_product_proactive-intelligence_click',
    iconKey: 'ai_assistant_proactive_ai',
  },
  {
    label: 'Content creation',
    sublabel: 'Create grounded, on-brand content',
    href: '/ai-assistant/content-creation',
    event: 'nav25_product_content-creation_click',
    iconKey: 'ai_assistant_content_creation',
  },
  {
    label: 'Multiplayer',
    sublabel: 'Create and refine work together',
    href: '/ai-assistant/multiplayer',
    event: 'nav25_product_multiplayer_click',
    iconKey: 'ai_assistant_multiplayer',
  },
  {
    label: 'Work execution',
    sublabel: 'Turn insight into action',
    href: '/ai-assistant/work-execution',
    event: 'nav25_product_work-execution_click',
    iconKey: 'ai_assistant_work_execution',
  },
  {
    label: 'Data analysis and research',
    sublabel: 'Turn context into insights',
    href: '/ai-assistant/research-and-analysis',
    event: 'nav25_product_data-analysis_click',
    iconKey: 'ai_assistant_research_and_analysis',
  },
  {
    label: 'Enterprise search',
    sublabel: 'Find answers across your company',
    href: '/enterprise-search',
    event: 'nav25_product_glean-search_click',
    iconKey: 'enterprise_search',
  },
];

export const PRODUCT_AGENTS_LINKS: NavLinkItem[] = [
  {
    label: 'Agent builder',
    sublabel: 'Build agents your way',
    href: '/ai-agents/agent-builder',
    event: 'nav25_product_agent-builder_click',
    iconKey: 'ai_agents_agent_builder',
  },
  {
    label: 'Agent orchestration',
    sublabel: 'Automate work across systems',
    href: '/ai-agents/agent-orchestration',
    event: 'nav25_product_agent-orchestration_click',
    iconKey: 'ai_agents_agent_orchestration',
  },
  {
    label: 'Agent governance',
    sublabel: 'Scale agents with control',
    href: '/ai-agents/agent-governance',
    event: 'nav25_product_agent-governance_click',
    iconKey: 'ai_agents_agent_governance',
  },
  {
    label: 'Agent library',
    sublabel: 'Discover trusted, reusable agents',
    href: '/ai-agents/agent-library',
    event: 'nav25_product_agent-library_click',
    iconKey: 'ai_agents_agent_library',
  },
];

export const CUSTOMERS_NAV_ITEMS = [
  {
    name: 'Booking.com',
    href: '/resources/customer-stories/booking-com',
    event: 'nav_customers_booking-com_click',
    icon: '/images/6127a8_6a6aaf7bb4d2265ed8dedf1c_booking-nav-customer.svg',
  },
  {
    name: 'Zillow',
    href: '/resources/customer-stories/zillow',
    event: 'nav_customers_zillow_click',
    icon: '/images/6127a8_6a6aaf7b8493f6e888669296_zillow-nav-customer.svg',
  },
  {
    name: 'TIME',
    href: '/resources/customer-stories/time',
    event: 'nav_customers_time_click',
    icon: '/images/6127a8_6a6aaf7b1dc4376704d0a56c_time-nav-customer.svg',
  },
  {
    name: 'Ericsson',
    href: '/resources/customer-stories/ericsson',
    event: 'nav_customers_ericsson_click',
    icon: '/images/6127a8_6a6aaf7bc5fe03a0884b75d1_Ericsson-nav-customer.svg',
  },
];

export const SOLUTIONS_DEPT_COL_1: NavLinkItem[] = [
  { label: 'All Teams', href: '/solutions/all-teams', event: 'nav25_solutions_all-teams_click', iconKey: 'solutions_all_teams' },
  { label: 'Engineering', href: '/solutions/departments/engineering', event: 'nav25_solutions_engineering_click', iconKey: 'solutions_departments_engineering' },
  { label: 'Customer Service', href: '/solutions/departments/customer-service', event: 'nav25_solutions_customer-service_click', iconKey: 'solutions_departments_customer_service' },
  { label: 'Sales', href: '/solutions/departments/sales', event: 'nav25_solutions_sales_click', iconKey: 'solutions_departments_sales' },
  { label: 'IT', href: '/solutions/departments/it-service-management', event: 'nav25_solutions_it_click', iconKey: 'solutions_departments_it_service_management' },
];

export const SOLUTIONS_DEPT_COL_2: NavLinkItem[] = [
  { label: 'Marketing', href: '/solutions/departments/marketing', event: 'nav25_solutions_marketing_click', iconKey: 'solutions_departments_marketing' },
  { label: 'B2B Marketing', href: '/solutions/departments/marketing/b2b', event: 'nav25_solutions_b2b-marketing_click', isChild: true },
  { label: 'B2C Marketing', href: '/solutions/departments/marketing/b2c', event: 'nav25_solutions_b2c-marketing_click', isChild: true },
  { label: 'People', href: '/solutions/departments/people', event: 'nav25_soutions_people_click', iconKey: 'solutions_departments_people' },
  { label: 'Finance', href: '/solutions/departments/finance', event: 'nav25_solutions_finance_click', iconKey: 'solutions_departments_finance' },
  { label: 'Legal', href: '/solutions/departments/legal', event: 'nav25_solutions_legal_click', iconKey: 'solutions_departments_legal' },
];

export const SOLUTIONS_IND_COL_1: NavLinkItem[] = [
  { label: 'Retail', href: '/solutions/industries/retail', event: 'nav25_solutions_retail_click', iconKey: 'solutions_industries_retail' },
  { label: 'Consumer Goods', href: '/solutions/industries/industrials/consumer-goods', event: 'nav25_solutions_consumer-goods_click', iconKey: 'solutions_industries_industrials_consumer_goods' },
  { label: 'Industrials', href: '/solutions/industries/industrials', event: 'nav25_solutions_industrials_click', iconKey: 'solutions_industries_industrials' },
  { label: 'Energy & Utilities', href: '/solutions/industries/industrials/energy-utilities', event: 'nav25_solutions_energy-and-utilities_click', isChild: true },
  { label: 'Manufacturing', href: '/solutions/industries/industrials/manufacturing', event: 'nav25_solutions_manufacturing_click', isChild: true },
  { label: 'Supply Chain', href: '/solutions/industries/industrials/supply-chain', event: 'nav25_solutions_supply-chain_click', isChild: true },
  { label: 'Professional Services', href: '/solutions/industries/professional-services', event: 'nav25_solutions_professional-services_click', iconKey: 'solutions_industries_professional_services' },
  { label: 'Consulting', href: '/solutions/industries/professional-services/consulting', event: 'nav25_solutions_consulting_click', isChild: true },
  { label: 'Construction', href: '/solutions/industries/professional-services/construction', event: 'nav25_solutions_construction_click', isChild: true },
  { label: 'IT Services', href: '/solutions/industries/professional-services/it-services', event: 'nav25_solutions_it_services_click', isChild: true },
];

export const SOLUTIONS_IND_COL_2: NavLinkItem[] = [
  { label: 'Financial Services', href: '/solutions/industries/financial-services', event: 'nav25_solutions_financial-services_click', iconKey: 'solutions_industries_financial_services' },
  { label: 'Banking', href: '/solutions/industries/financial-services/banking', event: 'nav25_solutions_financial-services_banking_click', isChild: true },
  { label: 'PE/VC', href: '/solutions/industries/financial-services/private-equity-venture-capital', event: 'nav25_solutions_financial-services_private-equity_click', isChild: true },
  { label: 'Asset management', href: '/solutions/industries/financial-services/asset-management', event: 'nav25_solutions_financial-services_asset-management_click', isChild: true },
  { label: 'Insurance', href: '/solutions/industries/financial-services/insurance', event: 'nav25_solutions_financial-services_insurance_click', isChild: true },
  { label: 'Government', href: '/solutions/industries/government', event: 'nav25_solutions_government_click', iconKey: 'solutions_industries_government' },
  { label: 'Healthcare', href: '/solutions/industries/healthcare', event: 'nav25_solutions_healthcare_click', iconKey: 'solutions_industries_healthcare' },
  { label: 'Life Sciences', href: '/solutions/industries/life-sciences', event: 'nav25_solutions_healthcare_life_sciences_click', isChild: true },
  { label: 'Higher Education', href: '/solutions/industries/higher-education', event: 'nav25_solutions_higher-ed_click', iconKey: 'solutions_industries_higher_education' },
];

export const RESOURCES_EXPLORE_LINKS = [
  { label: 'Guides', href: '/resources/guides', event: 'nav25_resources_guides_click' },
  { label: 'Product Videos', href: '/resources/product-videos', event: 'nav25_resources_product-videos_click' },
  { label: 'Blog', href: '/blog', event: 'nav25_resources_blog_click' },
  { label: 'Webinars', href: '/webinars', event: 'nav25_resources_webinars_click' },
];

export const RESOURCES_ENGAGE_LINKS = [
  { label: 'Sank:GO 2026', href: '/events/sank-go-2026', event: 'nav25_resources_sank-go_click' },
  { label: 'Sankiverse Community', href: '/community', event: 'nav25_resources_community_click' },
];

export const RESOURCES_SUPPORT_LINKS = [
  { label: 'Help Center', href: '/help', event: 'nav25_resources_help-center_click' },
  { label: 'Developers', href: '/developers', event: 'nav25_resources_developers_click' },
  { label: 'Partners', href: '/partners', event: 'nav25_resources_partners_click' },
];

export const COMPANY_LINKS = [
  { label: 'About us', href: '/about', event: 'nav25_company_about_click' },
  { label: 'Sank on Sank', href: '/about/ai-at-sank', event: 'nav25_company_sank-on-sank_click' },
  { label: 'Story', href: '/about/sank-story', event: 'nav25_company_story_click' },
  { label: 'Culture', href: '/about/culture-and-values', event: 'nav25_company_culture_click' },
  { label: 'Careers', href: '/careers', event: 'nav25_company_careers_click' },
];

