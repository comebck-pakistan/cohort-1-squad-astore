import { createFileRoute } from "@tanstack/react-router";

import Navbar from "@/components/landing/Navbar";
import Hero from "@/components/landing/Hero";
import ProblemSection from "@/components/landing/ProblemSection";
import FeaturesSection from "@/components/landing/FeaturesSection";
import DashboardPreview from "@/components/landing/DashboardPreview";
import SupportedExams from "@/components/landing/SupportedExams";
import CTASection from "@/components/landing/CTASection";
import Footer from "@/components/landing/Footer";

export const Route = createFileRoute("/")({
  component: LandingPage,
});

function LandingPage() {
  return (
    <>
  <Navbar />

  <main className="bg-white dark:bg-[#0B1220]">
    <Hero />
    <ProblemSection />
    <FeaturesSection />
    <DashboardPreview />
    <CTASection />
    <Footer />
  </main>
</>
  );
}