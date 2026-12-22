
const style = document.createElement('style');
style.id = 'playwright-export-overrides';
style.textContent = `
  /* Widen feed to fit 1080px slides */
  .feed {
    max-width: none !important;
    width: 1150px !important;
    padding: 0 35px !important;
    margin: 0 auto !important;
  }
  /* Force exact slide dimensions */
  .ig-slide-inner {
    width: 1080px !important;
    height: 1350px !important;
    max-width: 1080px !important;
    max-height: 1350px !important;
    aspect-ratio: auto !important;
  }
  /* Scale fonts for 1080px canvas */
  .s1-title       { font-size: clamp(26px, 5.5vw, 56px) !important; }
  .slide-heading  { font-size: clamp(23px, 4.8vw, 56px) !important; }
  .body-p         { font-size: clamp(13px, 2.7vw, 34px) !important; }
  .s1-subtitle    { font-size: clamp(14px, 2.7vw, 32px) !important; }
  .s1-tldr        { font-size: clamp(12px, 2.3vw, 28px) !important; }
  .s1-swipe       { font-size: 26px !important; }
  .slide-number,
  .slide-hero-number { font-size: 26px !important; margin-bottom: 14px !important; }
  .counter-label  { font-size: 22px !important; }
  .counter-dot    { width: 14px !important; height: 14px !important; }
  .counter-dot.active { width: 42px !important; border-radius: 7px !important; }
  .slide-hero-heading { font-size: clamp(29px, 5.8vw, 64px) !important; }
  .slide-hero-body    { font-size: clamp(13px, 2.45vw, 28px) !important; line-height: 1.52 !important; }
  .closing-card   { width: min(100%, 720px) !important; padding: 48px 54px 56px !important; border-radius: 30px !important; }
  .closing-avatar { width: 168px !important; height: 168px !important; border-width: 4px !important; margin-bottom: 28px !important; }
  .closing-name   { font-size: clamp(36px, 5.5vw, 64px) !important; }
  .closing-cta    { font-size: clamp(15px, 2.2vw, 26px) !important; }
  .closing-handle { font-size: clamp(18px, 2.4vw, 30px) !important; }
  .closing-website { font-size: clamp(18px, 2.5vw, 30px) !important; padding: 18px 42px !important; }
  .cta-title      { font-size: clamp(20px, 4.5vw, 52px) !important; }
  .cta-body       { font-size: clamp(12px, 2.4vw, 30px) !important; }
  .feature-title  { font-size: clamp(11px, 2.2vw, 28px) !important; }
  .feature-body   { font-size: clamp(10px, 2vw, 24px) !important; }
  .summary-title  { font-size: clamp(11px, 2.2vw, 28px) !important; }
  .summary-body   { font-size: clamp(10px, 2vw, 24px) !important; }
  .summary-item .summary-icon { width: 32px !important; height: 32px !important; }
  .summary-item .summary-icon svg { width: 24px !important; height: 24px !important; }
  .stat-number    { font-size: clamp(18px, 4vw, 42px) !important; }
  .insight-card   { font-size: clamp(11px, 2.2vw, 26px) !important; }
  /* Adjust padding for larger canvas */
  .slide-content      { padding: 52px 40px 44px !important; }
  .slide-1-content    { padding: 44px 40px 68px !important; }
  .slide-hero-content { padding: 44px 40px 160px !important; }
  .slide-presentation { padding: 44px 40px 160px !important; }
  .slide-hero-main,
  .slide-presentation-copy { max-height: calc(100% - 190px) !important; }
  /* Larger watermark for export */
  .creator-watermark       { padding: 16px 28px 16px 16px !important; gap: 18px !important; }
  .creator-watermark-avatar { width: 72px !important; height: 72px !important; border-width: 3px !important; }
  .creator-watermark-name  { font-size: 24px !important; max-width: 260px !important; }
  .creator-watermark-handle { font-size: 18px !important; max-width: 260px !important; }
`;
document.head.appendChild(style);
const s = document.createElement('style');s.id = 'playwright-export-pov';s.textContent = `
  .pov-presentation {
    padding: 88px 80px 150px !important;
    justify-content: center !important;
  }
  .pov-copy {
    max-width: 100% !important;
    max-height: none !important;
  }
  .pov-presentation .slide-hero-number {
    font-size: 26px !important;
  }
  .pov-statement-heading {
    font-size: 84px !important;
    line-height: 1.04 !important;
    letter-spacing: -0.02em !important;
    margin-top: 22px !important;
    text-wrap: balance;
  }
  .pov-statement-body {
    font-size: 36px !important;
    line-height: 1.42 !important;
    margin-top: 36px !important;
    max-width: 30ch;
    text-wrap: pretty;
  }
  .pov-footer {
    left: 80px !important;
    right: 80px !important;
    bottom: 56px !important;
    font-size: 22px !important;
  }
  [data-layout="pov-hook"] {
    justify-content: flex-start !important;
    padding-top: 92px !important;
  }
  .pov-hook-heading {
    font-size: 92px !important;
    line-height: 1.0 !important;
    letter-spacing: -0.025em !important;
    max-width: 92% !important;
    text-wrap: balance;
  }
  .pov-hook-sub {
    font-size: 34px !important;
    line-height: 1.3 !important;
    max-width: 70% !important;
    margin-top: 24px !important;
  }
  .pov-checklist {
    gap: 30px !important;
    margin-top: 52px !important;
  }
  .pov-check-item {
    font-size: 36px !important;
    gap: 24px !important;
    line-height: 1.2 !important;
    align-items: center !important;
  }
  .pov-check-icon {
    flex: 0 0 52px !important;
    height: 52px !important;
    border-radius: 12px !important;
  }
  .pov-check-icon svg {
    width: 32px !important;
    height: 32px !important;
  }
  .pov-cta-sentence {
    font-size: 44px !important;
    line-height: 1.14 !important;
    max-width: 22ch !important;
    margin: 0 auto 28px !important;
    text-wrap: balance;
  }
  .pov-cta-website {
    font-size: 20px !important;
  }
  .pov-quote-card {
    padding: 32px !important;
    margin-top: 36px !important;
  }
  .pov-quote-card .quote-text {
    font-size: 38px !important;
    line-height: 1.35 !important;
  }
  .quote-attribution {
    gap: 18px !important;
    margin-top: 18px !important;
  }
  .quote-avatar {
    flex-basis: 60px !important;
    width: 60px !important;
    height: 60px !important;
    font-size: 28px !important;
  }
  .quote-name, .quote-handle {
    font-size: 26px !important;
  }
`;document.head.appendChild(s);