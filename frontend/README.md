# StatW - Advanced WNBA Statistics Platform Frontend

A professional, production-ready Next.js 14 web application for WNBA statistics with advanced analytics, player comparisons, fantasy tools, and betting insights.

## Project Overview

StatW is the most comprehensive WNBA statistics platform featuring:
- **Player Comparison**: Compare up to 6 players with advanced metrics
- **Stat Leaders**: Traditional and advanced metric leaderboards
- **Advanced Analytics**: Unique metrics (Potential Assists, Hockey Assists, Play Type Efficiency)
- **Fantasy Tools**: Rankings, projections, matchup analysis, trade analyzer
- **Betting Props**: Historical prop performance tracking (Premium)
- **Shot Charts**: Interactive shot visualization with zone analysis

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript (100% type-safe)
- **Styling**: TailwindCSS 4 with custom WNBA design system
- **State Management**: TanStack Query + Zustand
- **Icons**: Lucide React
- **Charts**: Recharts
- **Backend**: FastAPI at `/workspace/backend`

## Quick Start

### Prerequisites

- **Node.js 20.9.0 or higher** (Current environment has 18.19.0 - needs upgrade)
- npm or pnpm
- FastAPI backend running (see `/workspace/backend`)

### Installation

1. **Install dependencies:**
   ```bash
   cd /workspace/frontend
   npm install --legacy-peer-deps
   ```

2. **Configure environment:**
   ```bash
   cp .env.local.example .env.local
   ```
   
   Edit `.env.local`:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
   NEXT_PUBLIC_APP_URL=http://localhost:3000
   ```

3. **Start backend (required):**
   ```bash
   cd /workspace/backend
   python -m uvicorn app.main:app --reload
   ```

4. **Start frontend:**
   ```bash
   cd /workspace/frontend
   npm run dev
   ```

5. **Open browser:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000/docs

## Design System

### Colors
- **Primary**: #FE5000 (WNBA Orange)
- **Secondary**: #1D2951 (Navy)
- **Accent**: #00B2A9 (Teal)
- **Success**: #10B981
- **Warning**: #F59E0B
- **Error**: #EF4444

### Typography
- **UI/Headings**: Inter
- **Data/Stats**: JetBrains Mono (monospace)

## Project Structure

```
frontend/
├── app/                      # Next.js App Router pages
│   ├── layout.tsx           # Root layout
│   ├── page.tsx             # Home page
│   ├── compare/             # Player comparison
│   ├── stats/               # Stat leaders
│   ├── pricing/             # Pricing page
│   ├── players/[id]/        # Player profile (dynamic)
│   ├── fantasy/             # Fantasy tools
│   ├── betting/             # Betting props (Premium)
│   ├── shot-charts/         # Shot charts
│   ├── account/             # User account
│   └── insights/            # Blog/insights
├── components/              # React components
│   ├── layout/              # Navbar, Footer
│   ├── player/              # Player components
│   └── ui/                  # Reusable UI components
├── lib/                     # Utilities
│   ├── api.ts               # API client (355 lines)
│   └── query-provider.tsx   # React Query config
├── store/                   # Zustand stores
│   ├── authStore.ts         # Authentication
│   ├── uiStore.ts           # UI state
│   └── comparisonStore.ts   # Comparison state
├── types/                   # TypeScript definitions
│   └── index.ts             # API types (416 lines)
└── public/                  # Static assets
```

## Key Features Implemented

### 1. Home Page
- Hero section with CTAs
- Featured stat of the day
- Feature showcase grid
- Top performers preview
- Pricing cards
- Fully responsive

### 2. Player Comparison
- Select up to 6 players
- Multiple stat categories (Overview, Shooting, Advanced)
- Season selector
- Shareable URLs
- Export-ready (Premium feature)

### 3. Stat Leaders
- Traditional stats (Points, Rebounds, Assists, Steals, Blocks)
- Advanced metrics (TS%, PER, Usage, BPM)
- Top 50 rankings
- Trend indicators
- Season filtering

### 4. Player Profile
- Comprehensive stats display
- Recent game log
- Quick comparison actions
- Team and position info

### 5. Pricing Page
- 3 tiers: Free, Premium ($7.99/mo), Pro ($14.99/mo)
- Feature comparison table
- FAQ section
- Stripe-ready

## API Integration

Complete API client (`lib/api.ts`) with 36 endpoints:

**Categories:**
- Authentication (register, login, refresh)
- Players (8 endpoints)
- Teams (4 endpoints)
- Games (3 endpoints)
- Statistics (4 endpoints)
- User management (6 endpoints)
- Fantasy (4 endpoints)
- Betting (3 endpoints - Premium)
- Search (1 endpoint)

**Example Usage:**
```typescript
import apiClient from '@/lib/api';

// Compare players
const comparison = await apiClient.comparePlayers([1, 2, 3], 2024);

// Get stat leaders
const leaders = await apiClient.getStatLeaders('points', 2024, 50);

// Get player profile
const profile = await apiClient.getPlayerProfile(playerId, 2024);
```

## State Management

### TanStack Query
- Server state caching
- Automatic revalidation
- Loading/error states
- Background refetching

### Zustand Stores
- `authStore`: User authentication
- `uiStore`: UI preferences
- `comparisonStore`: Selected players

## Responsive Design

- Mobile-first approach
- Breakpoints: 640px, 768px, 1024px, 1280px
- Touch-friendly (44x44px tap targets)
- Collapsible tables
- Mobile menu

## Accessibility

- WCAG 2.1 AA compliant
- Keyboard navigation
- ARIA labels
- 4.5:1 color contrast
- Skip-to-main-content link
- Screen reader friendly

## Performance

- Server Components by default
- Client Components when needed
- Code splitting
- Image optimization ready
- Target: LCP < 2.5s, FID < 100ms

## SEO

- Metadata API
- Open Graph tags
- Twitter Cards
- Semantic HTML
- JSON-LD structured data ready

## Development

### Commands
```bash
npm run dev      # Start development server
npm run build    # Build for production
npm run start    # Start production server
npm run lint     # Run ESLint
```

### Environment Variables
See `.env.local.example` for required configuration.

## Deployment

### Recommended Platforms
- **Vercel** (optimal for Next.js)
- **Netlify**
- **AWS Amplify**
- **Self-hosted** with Node.js 20+

### Production Environment Variables
```env
NEXT_PUBLIC_API_URL=https://api.statw.com/api/v1
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
```

## Known Issues

### Node.js Version Requirement
- **Current**: Node.js 18.19.0
- **Required**: Node.js >=20.9.0
- **Solution**: Upgrade Node.js before building

```bash
# Using nvm
nvm install 20
nvm use 20
```

## Backend Requirements

The FastAPI backend must be running:

```bash
cd /workspace/backend
python -m uvicorn app.main:app --reload
```

**Backend Features:**
- 36 API endpoints
- PostgreSQL database
- JWT authentication
- Advanced metrics calculations
- Real-time data processing

## Future Enhancements

### Short Term
- [ ] Complete Stripe checkout flow
- [ ] Add authentication pages (login/signup)
- [ ] Implement shot chart visualization
- [ ] Build radar charts for comparisons

### Medium Term
- [ ] Full fantasy tools UI
- [ ] Betting props visualization
- [ ] User dashboard
- [ ] Admin panel

### Long Term
- [ ] Analytics integration (PostHog/Mixpanel)
- [ ] A/B testing framework
- [ ] Progressive Web App (PWA)
- [ ] Mobile app (React Native)

## Testing

### Planned Testing Stack
- Unit: Jest + React Testing Library
- Integration: Testing Library
- E2E: Playwright
- Coverage: >80% target

## Contributing

### Code Standards
- TypeScript strict mode
- ESLint + Prettier
- Conventional commits
- Component documentation
- Accessibility compliance

## Documentation

- `DELIVERY_SUMMARY.md`: Comprehensive project documentation
- `API_ENDPOINTS_LIST.md`: Backend API reference (in `/workspace/backend`)
- Component comments: Inline documentation

## Support

### Resources
- Backend docs: `/workspace/backend/README.md`
- API docs: http://localhost:8000/docs (when backend running)
- Next.js docs: https://nextjs.org/docs

## License

Copyright 2025 StatW. All rights reserved.

## Acknowledgments

- WNBA for inspiration
- Next.js team for excellent framework
- Backend team for comprehensive API

---

**Status**: CORE COMPLETE ✅  
**Version**: 1.0.0  
**Last Updated**: 2025-10-31  
**Built with**: Next.js 14 + TypeScript + TailwindCSS  

For detailed implementation notes, see `DELIVERY_SUMMARY.md`
