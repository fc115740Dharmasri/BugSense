import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Bug,
  CopyCheck,
  Cpu,
  FolderKanban,
  Gauge,
  FileText,
  Users,
  Send,
  Sparkles,
  CheckCircle2,
  ArrowRight,
  Menu,
  X,
  ShieldCheck,
} from "lucide-react";
import "../styles/Home.css";

const features = [
  {
    title: "Duplicate Bug Detection",
    description: "Identify potentially duplicate bug reports automatically.",
    icon: CopyCheck,
    color: "purple",
  },
  {
    title: "NLP-Based Similarity Analysis",
    description: "Uses TF-IDF and Cosine Similarity to compare bug reports.",
    icon: Cpu,
    color: "blue",
  },
  {
    title: "Project-Based Detection",
    description: "Compare reports within the selected software project.",
    icon: FolderKanban,
    color: "green",
  },
  {
    title: "Similarity Scores",
    description: "Display matching reports and their similarity scores.",
    icon: Gauge,
    color: "orange",
  },
  {
    title: "Bug Report Management",
    description: "Submit, view, and manage bug reports easily.",
    icon: FileText,
    color: "pink",
  },
  {
    title: "Team Collaboration",
    description: "Support shared project bug report management.",
    icon: Users,
    color: "indigo",
  },
];

const steps = [
  {
    step: 1,
    title: "Submit a Bug Report",
    description:
      "Select your software project and enter the bug summary and description.",
    icon: Send,
  },
  {
    step: 2,
    title: "Analyze Similarity Using NLP",
    description:
      "BugSense preprocesses the report and computes TF-IDF vectors with Cosine Similarity.",
    icon: Sparkles,
  },
  {
    step: 3,
    title: "View Potential Duplicate Reports",
    description:
      "Review ranked matching reports and similarity scores within the same project.",
    icon: CheckCircle2,
  },
];

function HeroIllustration() {
  return (
    <div className="home-illustration-card">
      <svg
        className="home-illustration-svg"
        viewBox="0 0 520 370"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label="Illustration showing BugSense analyzing a new bug report and identifying similar duplicate reports using NLP similarity scores"
      >
        {/* Background tint panel */}
        <rect width="520" height="370" rx="14" fill="#F8F9FC" />

        {/* Subtle decorative circles */}
        <circle cx="465" cy="52" r="36" fill="#EEEDFF" />
        <circle cx="54" cy="322" r="28" fill="#E8F2FF" />

        {/* Window bar */}
        <rect x="24" y="20" width="472" height="36" rx="9" fill="#FFFFFF" stroke="#E9EDF3" />
        <circle cx="44" cy="38" r="5" fill="#FCA5A5" />
        <circle cx="60" cy="38" r="5" fill="#FCD34D" />
        <circle cx="76" cy="38" r="5" fill="#86EFAC" />
        <rect x="104" y="32" width="142" height="12" rx="6" fill="#EEF2FF" />
        <rect x="404" y="29" width="76" height="18" rx="9" fill="#4F46E5" />
        <text x="442" y="42" textAnchor="middle" fill="#FFFFFF" fontSize="9" fontWeight="700">
          NLP ACTIVE
        </text>

        {/* Left Card: New Bug Report */}
        <rect x="24" y="76" width="210" height="148" rx="12" fill="#FFFFFF" stroke="#E9EDF3" />
        <rect x="40" y="92" width="32" height="32" rx="8" fill="#EEEDFF" />
        <path
          d="M56 101c-3.5 0-6 2.5-6 6v4c0 3.5 2.5 6 6 6s6-2.5 6-6v-4c0-3.5-2.5-6-6-6z"
          stroke="#4F46E5"
          strokeWidth="1.8"
        />
        <line x1="50" y1="108" x2="62" y2="108" stroke="#4F46E5" strokeWidth="1.6" />
        <line x1="47" y1="106" x2="50" y2="108" stroke="#4F46E5" strokeWidth="1.5" strokeLinecap="round" />
        <line x1="65" y1="106" x2="62" y2="108" stroke="#4F46E5" strokeWidth="1.5" strokeLinecap="round" />
        <text x="82" y="106" fill="#1E293B" fontSize="11.5" fontWeight="700">
          New Bug Report
        </text>
        <text x="82" y="120" fill="#94A3B8" fontSize="9.5">
          Selected Project: VS Code
        </text>
        <rect x="40" y="138" width="178" height="10" rx="5" fill="#E2E8F0" />
        <rect x="40" y="156" width="150" height="8" rx="4" fill="#EDF0F5" />
        <rect x="40" y="170" width="166" height="8" rx="4" fill="#EDF0F5" />
        <rect x="40" y="192" width="84" height="18" rx="9" fill="#E5F8EF" />
        <text x="82" y="204" textAnchor="middle" fill="#15803D" fontSize="8.5" fontWeight="700">
          TF-IDF Vector
        </text>

        {/* Connector Flow */}
        <path d="M234 150 H282" stroke="#4F46E5" strokeWidth="2.4" strokeDasharray="5 4" />
        <circle cx="258" cy="150" r="18" fill="#4F46E5" />
        <path
          d="M251 150 L256 155 L266 144"
          stroke="#FFFFFF"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Right Card: Matched Duplicate Results */}
        <rect x="282" y="76" width="214" height="270" rx="12" fill="#FFFFFF" stroke="#E9EDF3" />
        <text x="300" y="102" fill="#1E293B" fontSize="12" fontWeight="700">
          Similarity Matches
        </text>
        <text x="300" y="116" fill="#94A3B8" fontSize="9.5">
          Same-project cosine ranking
        </text>

        {/* Match Row 1 */}
        <rect x="298" y="130" width="182" height="62" rx="9" fill="#FAF9FF" stroke="#C7C4FF" />
        <text x="310" y="148" fill="#1E293B" fontSize="10" fontWeight="700">
          #1420 · Crash on terminal split
        </text>
        <rect x="310" y="159" width="110" height="7" rx="3.5" fill="#E2E8F0" />
        <rect x="310" y="159" width="102" height="7" rx="3.5" fill="#4F46E5" />
        <text x="428" y="166" fill="#4F46E5" fontSize="9.5" fontWeight="700">
          93%
        </text>
        <rect x="310" y="172" width="78" height="14" rx="7" fill="#FFF1E8" />
        <text x="349" y="182" textAnchor="middle" fill="#DC6B30" fontSize="7.5" fontWeight="700">
          Possible Duplicate
        </text>

        {/* Match Row 2 */}
        <rect x="298" y="202" width="182" height="60" rx="9" fill="#F8F9FC" stroke="#EDF0F5" />
        <text x="310" y="220" fill="#334155" fontSize="10" fontWeight="700">
          #1184 · Pane resize error
        </text>
        <rect x="310" y="231" width="110" height="7" rx="3.5" fill="#E2E8F0" />
        <rect x="310" y="231" width="84" height="7" rx="3.5" fill="#6366F1" />
        <text x="428" y="238" fill="#6366F1" fontSize="9.5" fontWeight="700">
          76%
        </text>
        <rect x="310" y="244" width="60" height="13" rx="6.5" fill="#EEF2FF" />
        <text x="340" y="253" textAnchor="middle" fill="#4F46E5" fontSize="7.5" fontWeight="700">
          High Match
        </text>

        {/* Match Row 3 */}
        <rect x="298" y="272" width="182" height="56" rx="9" fill="#F8F9FC" stroke="#EDF0F5" />
        <text x="310" y="290" fill="#334155" fontSize="10" fontWeight="700">
          #0972 · Layout tab freeze
        </text>
        <rect x="310" y="301" width="110" height="7" rx="3.5" fill="#E2E8F0" />
        <rect x="310" y="301" width="46" height="7" rx="3.5" fill="#94A3B8" />
        <text x="428" y="308" fill="#64748B" fontSize="9.5" fontWeight="700">
          42%
        </text>

        {/* Bottom Left NLP Pipeline Card */}
        <rect x="24" y="244" width="210" height="102" rx="12" fill="#FFFFFF" stroke="#E9EDF3" />
        <text x="40" y="268" fill="#1E293B" fontSize="11" fontWeight="700">
          Cosine Similarity Pipeline
        </text>
        <rect x="40" y="282" width="52" height="24" rx="6" fill="#EEEDFF" />
        <text x="66" y="297" textAnchor="middle" fill="#4F46E5" fontSize="8.5" fontWeight="700">
          Clean
        </text>
        <path d="M95 294 H103" stroke="#94A3B8" strokeWidth="1.6" />
        <rect x="106" y="282" width="54" height="24" rx="6" fill="#E8F2FF" />
        <text x="133" y="297" textAnchor="middle" fill="#2563EB" fontSize="8.5" fontWeight="700">
          TF-IDF
        </text>
        <path d="M163 294 H171" stroke="#94A3B8" strokeWidth="1.6" />
        <rect x="174" y="282" width="44" height="24" rx="6" fill="#E5F8EF" />
        <text x="196" y="297" textAnchor="middle" fill="#15803D" fontSize="8.5" fontWeight="700">
          Rank
        </text>
        <text x="40" y="328" fill="#94A3B8" fontSize="9">
          Fast, isolated same-project comparison
        </text>
      </svg>
    </div>
  );
}

function Home() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const scrollToSection = (sectionId) => {
    setMobileMenuOpen(false);
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <div className="home-page" id="home">
      {/* A. Top Navigation Bar */}
      <header className="home-navbar">
        <div className="home-container home-navbar-inner">
          <button
            type="button"
            className="home-brand"
            style={{ background: "transparent", border: "none", padding: 0 }}
            onClick={() => scrollToSection("home")}
          >
            <div className="home-brand-icon">
              <Bug size={21} />
            </div>
            <div className="home-brand-text" style={{ textAlign: "left" }}>
              <strong>BugSense</strong>
              <span>Duplicate Bug Detection</span>
            </div>
          </button>

          <nav className="home-nav-links" aria-label="Main navigation">
            <button
              type="button"
              className="home-nav-link"
              onClick={() => scrollToSection("home")}
            >
              Home
            </button>
            <button
              type="button"
              className="home-nav-link"
              onClick={() => scrollToSection("about")}
            >
              About
            </button>
            <button
              type="button"
              className="home-nav-link"
              onClick={() => scrollToSection("features")}
            >
              Features
            </button>
          </nav>

          <div className="home-nav-actions">
            <Link to="/login" className="home-btn home-btn-outline home-btn-nav">
              Login
            </Link>
            <Link
              to="/register"
              className="home-btn home-btn-primary home-btn-nav"
            >
              Get Started
            </Link>
          </div>

          <button
            type="button"
            className="home-mobile-toggle"
            aria-label={mobileMenuOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        <div className={`home-mobile-menu ${mobileMenuOpen ? "open" : ""}`}>
          <button
            type="button"
            className="home-nav-link"
            onClick={() => scrollToSection("home")}
          >
            Home
          </button>
          <button
            type="button"
            className="home-nav-link"
            onClick={() => scrollToSection("about")}
          >
            About
          </button>
          <button
            type="button"
            className="home-nav-link"
            onClick={() => scrollToSection("features")}
          >
            Features
          </button>
          <div className="home-mobile-actions">
            <Link to="/login" className="home-btn home-btn-outline">
              Login
            </Link>
            <Link to="/register" className="home-btn home-btn-primary">
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* B. Hero Section */}
      <section className="home-hero">
        <div className="home-container home-hero-grid">
          <div>
            <div className="home-eyebrow">
              <Sparkles size={13} />
              NLP-Powered Bug Report Intelligence
            </div>

            <h1 className="home-hero-title">
              Find Duplicate Bugs. Save Time.{" "}
              <span>Improve Software Quality.</span>
            </h1>

            <p className="home-hero-desc">
              BugSense is an intelligent duplicate software bug report detection
              system that helps development teams identify similar bug reports
              using Natural Language Processing (NLP).
            </p>

            <div className="home-hero-actions">
              <Link to="/register" className="home-btn home-btn-primary">
                Get Started
                <ArrowRight size={16} />
              </Link>
              <Link to="/login" className="home-btn home-btn-outline">
                Login
              </Link>
            </div>

            <div className="home-hero-meta">
              <span className="home-hero-meta-item">
                <CheckCircle2 size={15} />
                TF-IDF &amp; Cosine Similarity
              </span>
              <span className="home-hero-meta-item">
                <CheckCircle2 size={15} />
                Project-Isolated Matching
              </span>
              <span className="home-hero-meta-item">
                <CheckCircle2 size={15} />
                Ranked Similarity Scores
              </span>
            </div>
          </div>

          <div className="home-hero-visual">
            <HeroIllustration />
          </div>
        </div>
      </section>

      {/* C. About BugSense Section */}
      <section className="home-section home-section-alt" id="about">
        <div className="home-container">
          <div className="home-about-card">
            <div className="home-about-text">
              <h2>What is BugSense?</h2>
              <p>
                BugSense helps software development teams identify potentially
                duplicate bug reports. By comparing new bug reports with
                existing reports in the same software project, it helps reduce
                repeated reports and makes bug management easier.
              </p>

              <div className="home-about-highlights">
                <div className="home-about-highlight">
                  <ShieldCheck size={17} />
                  <span>
                    Compares reports strictly within the selected software
                    project
                  </span>
                </div>
                <div className="home-about-highlight">
                  <Cpu size={17} />
                  <span>
                    Uses consistent NLP preprocessing and project-specific TF-IDF
                    models
                  </span>
                </div>
                <div className="home-about-highlight">
                  <CopyCheck size={17} />
                  <span>
                    Surfaces top matching reports with transparent similarity
                    scores
                  </span>
                </div>
              </div>
            </div>

            <div className="home-about-panel">
              <div className="home-mini-stat">
                <div className="home-mini-stat-icon purple">
                  <Cpu size={19} />
                </div>
                <strong>Smart NLP</strong>
                <span>Text cleaning &amp; TF-IDF vectorization</span>
              </div>

              <div className="home-mini-stat">
                <div className="home-mini-stat-icon blue">
                  <FolderKanban size={19} />
                </div>
                <strong>Isolated Projects</strong>
                <span>Accurate same-project comparisons</span>
              </div>

              <div className="home-mini-stat">
                <div className="home-mini-stat-icon green">
                  <Gauge size={19} />
                </div>
                <strong>Clear Scores</strong>
                <span>Top-K ranked cosine similarity results</span>
              </div>

              <div className="home-mini-stat">
                <div className="home-mini-stat-icon orange">
                  <Users size={19} />
                </div>
                <strong>Team Ready</strong>
                <span>Streamlined bug triage &amp; sharing</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* D. Features Section */}
      <section className="home-section" id="features">
        <div className="home-container">
          <div className="home-section-heading">
            <h2>Key Features</h2>
            <p>
              Everything your development team needs to submit, analyze, and
              manage software bug reports efficiently.
            </p>
          </div>

          <div className="home-features-grid">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <div className="home-feature-card" key={feature.title}>
                  <div className={`home-feature-icon ${feature.color}`}>
                    <Icon size={23} />
                  </div>
                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* E. How It Works Section */}
      <section className="home-section home-section-alt" id="how-it-works">
        <div className="home-container">
          <div className="home-section-heading">
            <h2>How It Works</h2>
            <p>
              A simple three-step workflow to detect duplicate bug reports in
              seconds.
            </p>
          </div>

          <div className="home-steps-grid">
            {steps.map((item, idx) => {
              const Icon = item.icon;
              return (
                <div className="home-step-card" key={item.step}>
                  <span className="home-step-number">{item.step}</span>
                  <div className="home-step-icon-wrap">
                    <Icon size={26} />
                  </div>
                  <h3>{item.title}</h3>
                  <p>{item.description}</p>
                  {idx < steps.length - 1 && (
                    <span className="home-step-arrow" aria-hidden="true">
                      <ArrowRight size={14} />
                    </span>
                  )}
                </div>
              );
            })}
          </div>

          <div className="home-cta-card">
            <div>
              <h3>Ready to reduce duplicate bug reports?</h3>
              <p>
                Create an account or log in to start analyzing your project bug
                reports with BugSense.
              </p>
            </div>
            <div className="home-cta-actions">
              <Link to="/register" className="home-btn home-btn-white">
                Get Started
                <ArrowRight size={16} />
              </Link>
              <Link to="/login" className="home-btn home-btn-ghost-white">
                Login
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* F. Footer */}
      <footer className="home-footer">
        <div className="home-container">
          <div className="home-footer-top">
            <div className="home-footer-brand">
              <div className="home-brand">
                <div className="home-brand-icon">
                  <Bug size={20} />
                </div>
                <div className="home-brand-text">
                  <strong>BugSense</strong>
                  <span>Duplicate Bug Detection</span>
                </div>
              </div>
              <p>
                Intelligent duplicate software bug report detection powered by
                NLP, TF-IDF vectorization, and Cosine Similarity.
              </p>
            </div>

            <div className="home-footer-groups">
              <div className="home-footer-group">
                <h4>Navigation</h4>
                <div className="home-footer-links">
                  <button
                    type="button"
                    className="home-footer-link"
                    onClick={() => scrollToSection("home")}
                  >
                    Home
                  </button>
                  <button
                    type="button"
                    className="home-footer-link"
                    onClick={() => scrollToSection("about")}
                  >
                    About
                  </button>
                  <button
                    type="button"
                    className="home-footer-link"
                    onClick={() => scrollToSection("features")}
                  >
                    Features
                  </button>
                </div>
              </div>

              <div className="home-footer-group">
                <h4>Account</h4>
                <div className="home-footer-links">
                  <Link to="/login" className="home-footer-link">
                    Login
                  </Link>
                  <Link to="/register" className="home-footer-link">
                    Register
                  </Link>
                </div>
              </div>
            </div>
          </div>

          <div className="home-footer-bottom">
            <span>© {new Date().getFullYear()} BugSense. All rights reserved.</span>
            <span>Smart Duplicate Bug Report Detection System</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default Home;
