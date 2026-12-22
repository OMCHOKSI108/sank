import Hero from '@/components/Hero';
import LogoMarquee from '@/components/LogoMarquee';
import EventBanner from '@/components/EventBanner';
import ProblemStatement from '@/components/ProblemStatement';
import SolutionSection from '@/components/SolutionSection';
import SecuritySection from '@/components/SecuritySection';
import StatisticsSection from '@/components/StatisticsSection';
import IndustryTabs from '@/components/IndustryTabs';
import CustomersAccordion from '@/components/CustomersAccordion';
import TestimonialsSlider from '@/components/TestimonialsSlider';
import PlatformGrid from '@/components/PlatformGrid';
import WorkAISection from '@/components/WorkAISection';
import SupportCards from '@/components/SupportCards';
import ResourcesSection from '@/components/ResourcesSection';
import BottomCTA from '@/components/BottomCTA';
import MotionController from '@/components/MotionController';
import SideNavRail from '@/components/SideNavRail';

export default function HomePage() {
  return (
    <>
      <main className="main-wrapper is-homeexp">
        <Hero />
        <LogoMarquee />
        <EventBanner />
        <ProblemStatement />
        <SolutionSection />
        <SecuritySection />
        <StatisticsSection />
        <IndustryTabs />
        <CustomersAccordion />
        <TestimonialsSlider />
        <PlatformGrid />
        <WorkAISection />
        <SupportCards />
        <ResourcesSection />
        <BottomCTA />
      </main>
      <SideNavRail />
      <MotionController />
    </>
  );
}
