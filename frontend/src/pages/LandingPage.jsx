import { Link } from "react-router-dom";
import {
  ArrowRight,
  Building2,
  ClipboardCheck,
  FileCheck2,
  Languages,
  Mic,
  ShieldCheck,
  Store,
  Utensils,
} from "lucide-react";

function LandingPage() {
  const isLoggedIn = Boolean(localStorage.getItem("access_token"));

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <div className="landing-brand">
          <strong>Vyapaar Sahayak</strong>
          <span>MSME Government Services Navigator</span>
        </div>
        <div className="landing-nav-actions">
          {isLoggedIn ? (
            <Link to="/dashboard" className="landing-btn primary">
              Go to Dashboard <ArrowRight size={15} />
            </Link>
          ) : (
            <>
              <Link to="/login" className="landing-btn ghost">
                Login
              </Link>
              <Link to="/register" className="landing-btn primary">
                Get Started <ArrowRight size={15} />
              </Link>
            </>
          )}
        </div>
      </header>

      <main>
        <section className="landing-hero">
          <div className="landing-pill">
            <Languages size={14} /> English · हिन्दी · తెలుగు
          </div>
          <h1>Navigate Indian MSME Registrations Naturally by Voice</h1>
          <p>
            Vyapaar Sahayak helps Indian small business owners understand their
            obligations, check rule-based eligibility, prepare document
            checklists, and track registration progress — with official portal
            links and zero guesswork.
          </p>
          <div className="landing-hero-actions">
            <Link
              to={isLoggedIn ? "/assistant" : "/register"}
              className="landing-btn primary large"
            >
              <Mic size={17} /> Start Free Guidance
            </Link>
            <Link to="/login" className="landing-btn outline large">
              Sign In to Your Account
            </Link>
          </div>
        </section>

        <section className="landing-section">
          <h2>How Vyapaar Sahayak Works</h2>
          <div className="landing-grid-4">
            <div className="landing-feature-card">
              <Mic size={24} />
              <h3>1. Speak Naturally</h3>
              <p>
                Describe your business in English, Hindi, or Telugu with
                hands-free silence detection and spoken responses.
              </p>
            </div>
            <div className="landing-feature-card">
              <ClipboardCheck size={24} />
              <h3>2. Check Eligibility</h3>
              <p>
                Versioned, source-linked rules evaluate Udyam, GST, FSSAI, and
                state Shops &amp; Establishments criteria transparently.
              </p>
            </div>
            <div className="landing-feature-card">
              <FileCheck2 size={24} />
              <h3>3. Prepare Documents</h3>
              <p>
                Generate mandatory vs. conditional checklists, track readiness,
                and export downloadable PDFs safely.
              </p>
            </div>
            <div className="landing-feature-card">
              <ShieldCheck size={24} />
              <h3>4. Apply Officially</h3>
              <p>
                Track preparation steps and manual reference IDs while filing
                directly on verified `.gov.in` portals.
              </p>
            </div>
          </div>
        </section>

        <section className="landing-section alt">
          <h2>Core Government Services Supported</h2>
          <div className="landing-grid-4">
            <div className="landing-service-card">
              <Building2 size={22} className="blue-text" />
              <h3>Udyam Registration</h3>
              <p>MSME classification under Ministry of MSME criteria.</p>
            </div>
            <div className="landing-service-card">
              <ShieldCheck size={22} className="green-text" />
              <h3>GST Registration</h3>
              <p>Threshold bands, compulsory triggers, and checklists.</p>
            </div>
            <div className="landing-service-card">
              <Utensils size={22} className="orange-text" />
              <h3>FSSAI Licensing</h3>
              <p>Food business categories and FoSCoS guidance.</p>
            </div>
            <div className="landing-service-card">
              <Store size={22} className="purple-text" />
              <h3>Shops &amp; Establishments</h3>
              <p>State-specific act review and labour portal links.</p>
            </div>
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        <p>
          <strong>Important Notice:</strong> Vyapaar Sahayak is an independent
          guidance and preparation platform. It does not impersonate or submit
          applications to government portals, and never asks for Aadhaar
          numbers, OTPs, or bank credentials in AI chat.
        </p>
      </footer>
    </div>
  );
}

export default LandingPage;
