
const style = document.createElement('style');
style.id = 'playwright-export-overrides-hd';
style.textContent = `
  .feed {
    max-width: none !important;
    width: 2300px !important;
    padding: 0 70px !important;
    margin: 0 auto !important;
  }
  .ig-slide-inner {
    width: 2160px !important;
    height: 2700px !important;
    max-width: 2160px !important;
    max-height: 2700px !important;
    aspect-ratio: auto !important;
  }
  .s1-title       { font-size: clamp(58px, 5.8vw, 126px) !important; }
  .slide-heading  { font-size: clamp(46px, 4.8vw, 112px) !important; }
  .body-p         { font-size: clamp(26px, 2.7vw, 68px) !important; }
  .s1-subtitle    { font-size: clamp(28px, 2.7vw, 64px) !important; }
  .s1-tldr        { font-size: clamp(24px, 2.3vw, 56px) !important; }
  .s1-swipe       { font-size: 52px !important; }
  .slide-number,
  .slide-hero-number { font-size: 52px !important; margin-bottom: 28px !important; }
  .counter-label  { font-size: 44px !important; }
  .counter-dot    { width: 28px !important; height: 28px !important; }
  .counter-dot.active { width: 84px !important; border-radius: 14px !important; }
  .slide-hero-heading { font-size: clamp(58px, 5.8vw, 126px) !important; }
  .slide-hero-body    { font-size: clamp(26px, 2.45vw, 56px) !important; line-height: 1.52 !important; }
  .closing-card   { width: min(100%, 1440px) !important; padding: 96px 108px 112px !important; border-radius: 60px !important; }
  .closing-avatar { width: 336px !important; height: 336px !important; border-width: 8px !important; margin-bottom: 56px !important; }
  .closing-name   { font-size: clamp(72px, 5.5vw, 128px) !important; }
  .closing-cta    { font-size: clamp(30px, 2.2vw, 52px) !important; }
  .closing-handle { font-size: clamp(36px, 2.4vw, 60px) !important; }
  .closing-website { font-size: clamp(36px, 2.5vw, 60px) !important; padding: 36px 84px !important; }
  .cta-title      { font-size: clamp(40px, 4.5vw, 104px) !important; }
  .cta-body       { font-size: clamp(24px, 2.4vw, 60px) !important; }
  .feature-title  { font-size: clamp(22px, 2.2vw, 56px) !important; }
  .feature-body   { font-size: clamp(20px, 2vw, 48px) !important; }
  .summary-title  { font-size: clamp(22px, 2.2vw, 56px) !important; }
  .summary-body   { font-size: clamp(20px, 2vw, 48px) !important; }
  .summary-item .summary-icon { width: 64px !important; height: 64px !important; }
  .summary-item .summary-icon svg { width: 48px !important; height: 48px !important; }
  .stat-number    { font-size: clamp(36px, 4vw, 84px) !important; }
  .insight-card   { font-size: clamp(22px, 2.2vw, 52px) !important; }
  .slide-content      { padding: 104px 80px 88px !important; }
  .slide-1-content    { padding: 88px 80px 136px !important; }
  .slide-hero-content { padding: 88px 80px 320px !important; }
  .slide-presentation { padding: 88px 80px 320px !important; }
  .slide-hero-main,
  .slide-presentation-copy { max-height: calc(100% - 380px) !important; }
  .creator-watermark       { padding: 32px 56px 32px 32px !important; gap: 36px !important; }
  .creator-watermark-avatar { width: 144px !important; height: 144px !important; border-width: 6px !important; }
  .creator-watermark-name  { font-size: 48px !important; max-width: 520px !important; }
  .creator-watermark-handle { font-size: 36px !important; max-width: 520px !important; }
`;
document.head.appendChild(style);
const s = document.createElement('style');s.id = 'playwright-export-pov';s.textContent = `
  .pov-presentation {
    padding: 176px 160px 300px !important;
    justify-content: center !important;
  }
  .pov-copy {
    max-width: 100% !important;
    max-height: none !important;
  }
  .pov-presentation .slide-hero-number {
    font-size: 52px !important;
  }
  .pov-statement-heading {
    font-size: 168px !important;
    line-height: 1.04 !important;
    letter-spacing: -0.02em !important;
    margin-top: 44px !important;
    text-wrap: balance;
  }
  .pov-statement-body {
    font-size: 72px !important;
    line-height: 1.42 !important;
    margin-top: 72px !important;
    max-width: 30ch;
    text-wrap: pretty;
  }
  .pov-footer {
    left: 160px !important;
    right: 160px !important;
    bottom: 112px !important;
    font-size: 44px !important;
  }
  [data-layout="pov-hook"] {
    justify-content: flex-start !important;
    padding-top: 184px !important;
  }
  .pov-hook-heading {
    font-size: 184px !important;
    line-height: 1.0 !important;
    letter-spacing: -0.025em !important;
    max-width: 92% !important;
    text-wrap: balance;
  }
  .pov-hook-sub {
    font-size: 68px !important;
    line-height: 1.3 !important;
    max-width: 70% !important;
    margin-top: 48px !important;
  }
  .pov-checklist {
    gap: 60px !important;
    margin-top: 104px !important;
  }
  .pov-check-item {
    font-size: 72px !important;
    gap: 48px !important;
    line-height: 1.2 !important;
    align-items: center !important;
  }
  .pov-check-icon {
    flex: 0 0 104px !important;
    height: 104px !important;
    border-radius: 24px !important;
  }
  .pov-check-icon svg {
    width: 64px !important;
    height: 64px !important;
  }
  .pov-cta-sentence {
    font-size: 88px !important;
    line-height: 1.14 !important;
    max-width: 22ch !important;
    margin: 0 auto 56px !important;
    text-wrap: balance;
  }
  .pov-cta-website {
    font-size: 40px !important;
  }
  .pov-quote-card {
    padding: 64px !important;
    margin-top: 72px !important;
  }
  .pov-quote-card .quote-text {
    font-size: 76px !important;
    line-height: 1.35 !important;
  }
  .quote-attribution {
    gap: 36px !important;
    margin-top: 36px !important;
  }
  .quote-avatar {
    flex-basis: 120px !important;
    width: 120px !important;
    height: 120px !important;
    font-size: 56px !important;
  }
  .quote-name, .quote-handle {
    font-size: 52px !important;
  }
`;document.head.appendChild(s);