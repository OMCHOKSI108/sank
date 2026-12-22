# Sank — Enterprise Work AI Website (Next.js App Router)

Conversion of the supplied static website HTML and `logo.png` into a clean, modular Next.js App Router + TypeScript + React project rebranded for **Sank**.

## Tech Stack

- **Next.js** `16.4.6` (App Router, `cacheComponents: true`, `partialPrefetching: true`, `reactCompiler: true`)
- **React** `19.3.0` & **TypeScript** `^5`
- **Styling**: Preserved design stylesheets (`app/styles/webflow.css`, `app/styles/splide-core.css`) + `app/globals.css` with self-hosted typography (`next/font/local` + `@font-face`)
- **Animations & Carousels**: `gsap` (`ScrollTrigger`, `SplitText`, `ScrollToPlugin`), `@splidejs/splide`, `@splidejs/splide-extension-auto-scroll`, `lucide-react`

## Getting Started

```bash
npm install
npm run dev
```

Open `http://localhost:3000` (or the alternate port printed in your terminal if port `3000` is already in use) in your browser.

### Available Scripts

| Command | Description |
| --- | --- |
| `npm run dev` | Starts Next.js development server (`next dev --webpack`) |
| `npm run build` | Builds production application (`next build --webpack`) |
| `npm run start` | Runs the built production server |
| `npm run lint` | Runs ESLint (`eslint-config-next`) |

> **Note on Webpack (`--webpack`)**: `package.json` configures `--webpack` for `dev` and `build` so the app runs cleanly via Next.js WASM bindings on Windows machines where `@next/swc-win32-x64-msvc` native bindings fail to load under Turbopack.

## Project Structure

```text
sank-website/
├── app/
│   ├── [...slug]/
│   │   └── page.tsx                 # Route preview stubs for unprovided subpages
│   ├── get-a-demo/
│   │   └── page.tsx                 # Dedicated /get-a-demo page with interactive preview form
│   ├── sign-in/
│   │   └── page.tsx                 # Dedicated /sign-in UI stub page
│   ├── styles/
│   │   ├── splide-core.css          # Self-hosted Splide carousel stylesheet
│   │   └── webflow.css              # Preserved layout, grid & responsive styles with localized assets
│   ├── apple-icon.png               # App icon derived from logo.png
│   ├── globals.css                  # Custom section overrides, local @font-face rules & modal styles
│   ├── icon.png                     # Favicon derived from logo.png
│   ├── layout.tsx                   # Root layout, local fonts, metadata, Navbar, Footer, MotionController
│   └── page.tsx                     # Homepage Server Component composing all 15 sections + SideNavRail
├── components/
│   ├── navbar/
│   │   ├── AnnouncementBanner.tsx   # Dismissible top Sank:GO / AI Token announcement banner
│   │   ├── CompanyDropdown.tsx      # Company desktop/mobile dropdown panel
│   │   ├── CustomersDropdown.tsx    # Customers mega dropdown panel
│   │   ├── MobileMenuDrawer.tsx     # Responsive hamburger menu & slide-over category sub-panes
│   │   ├── NavSearchBox.tsx         # Local header search input & live suggestion dropdown (#sank_search_component)
│   │   ├── ProductDropdown.tsx      # Product mega dropdown panel
│   │   ├── ResourcesDropdown.tsx    # Resources dropdown panel with featured card & hover sweep
│   │   ├── SolutionsDropdown.tsx    # Solutions Departments/Industries dropdown & quiz card
│   │   └── types.ts                 # Shared navigation types and keys
│   ├── BottomCTA.tsx
│   ├── CookieConsentModal.tsx       # Frontend privacy & cookie preferences modal
│   ├── CustomersAccordion.tsx       # 5-item expandable customer stories accordion
│   ├── DemoFormClient.tsx           # Interactive frontend-only preview forms for /get-a-demo & /sign-in
│   ├── EventBanner.tsx
│   ├── Footer.tsx                   # Footer links, AI prompt links, locale dropdown & privacy trigger
│   ├── Hero.tsx                     # Typing prompt animation, prompt pills, Hero video modal & CTA links
│   ├── IndustryTabs.tsx             # 6 interactive industry tabs with timed progress & tab switching
│   ├── LogoMarquee.tsx              # Splide auto-scrolling customer logo marquee
│   ├── MotionController.tsx         # GSAP ScrollTrigger & SplitText motion reveals + route/StrictMode lifecycle
│   ├── Navbar.tsx                   # Sticky navbar controller & desktop/mobile dropdown orchestrator
│   ├── NavIcons.tsx                 # Inline SVG icon components extracted cleanly into TSX
│   ├── PlatformGrid.tsx
│   ├── ProblemStatement.tsx         # Animated mechanical odometer token counter & 3 problem statement cards
│   ├── ResourcesSection.tsx
│   ├── SecuritySection.tsx
│   ├── SharedIcons.tsx
│   ├── SideNavRail.tsx              # Fixed scroll-spy section rail
│   ├── SolutionSection.tsx
│   ├── StatisticsSection.tsx
│   ├── SupportCards.tsx
│   ├── TestimonialsSlider.tsx       # Infinite desktop rail, prev/next controls, swipe & inline video player
│   ├── VideoModal.tsx
│   └── WorkAISection.tsx
├── data/
│   └── siteData.ts                  # Structured navigation items, search index, cards, tabs & testimonials
├── public/
│   ├── favicon.png
│   ├── logo.png                     # Provided Sank logo
│   ├── fonts/                       # Self-hosted Inter, PolySans, GalaxieCopernicus, PPAcma + google/*.woff2
│   ├── images/                      # Localized images, badges, SVG logos, and backgrounds
│   ├── lottie/                      # Localized Lottie JSON asset
│   └── videos/                      # Localized MP4 preview & testimonial videos
├── next.config.ts
├── tsconfig.json
└── package.json
```

## Branding, Asset Localization & Limitations

### Branding Updates
- All visible copy, navigation labels, headings, copyright notices, page title, metadata, and alt/prompt text were updated from **Glean** to **Sank** (`Sank Technologies, Inc.`).
- The original brand logo and favicons were replaced with the provided `logo.png` (`public/logo.png`, `public/favicon.png`, `app/icon.png`, `app/apple-icon.png`), plus a matching HTML/CSS Sank lockup (`Sank` / `Sank:GO 2026`).
- Original CSS class names and interactive layout hooks (`webflow.css`) were retained intentionally so the responsive grids, typography scale, hover transitions, and animations match the original site faithfully.
- Third-party analytics, HubSpot/Marketo/OneTrust/Webflow external runtime embeds, and original company service tokens were removed.

### Self-Hosted Assets & CSS Notes
- External fonts (`Inter`, `PolySans`, `GalaxieCopernicus`, `PPAcma`), Google Fonts (`PT Serif`, `DM Mono`, `M PLUS 2` in `public/fonts/google/`), images, videos, and Lottie JSON were downloaded locally under `public/`. `next/font/local` is configured in `app/layout.tsx` so production builds run offline without fetching `fonts.googleapis.com`.
- Note on CSS cleanup: 4 unused secondary-template background selectors inside `app/styles/webflow.css` (`.section-glean-copilot-hero`, `.security-thank-you_bg-image`, `.div-block-31-2-2`, `.security-hero_bg-image`) had corrupted/stripped URL values and were normalized to `background-image:none` so PostCSS parses cleanly.

### Frontend-Only Scope & Unprovided Pages
- **Only the homepage HTML was supplied**: `/get-a-demo` and `/sign-in` have dedicated Next.js pages (`app/get-a-demo/page.tsx`, `app/sign-in/page.tsx`) backed by `DemoFormClient.tsx` for frontend-only UI submissions without external CRM/SSO backends. Other secondary links render clean preview routes via `app/[...slug]/page.tsx`.
- **Header Search (`#sank_search_component`)**: Replaced with an instant local client-side search dropdown filtering `SEARCH_INDEX` in `data/siteData.ts` and navigating cleanly to local routes.
- **Cookie Preferences ("Cookie Preferences") & Locale Switcher**: Reimplemented cleanly in React state (`components/CookieConsentModal.tsx` and `components/Footer.tsx`).
- **Browser Testing Notice**: TypeScript (`npx tsc --noEmit`), ESLint (`npm run lint`), PostCSS CSS validation across all stylesheets, asset path checks, and Next.js production build (`npm run build`) succeeded cleanly. Automated Chrome DevTools browser verification could not connect in this session because Chrome remote debugging (`chrome://inspect/#remote-debugging` / `DevToolsActivePort`) was not enabled on the host browser.
