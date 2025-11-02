# Frontend Web - StatW Web Application

This directory contains the web application for StatW, built with React/Next.js for browser-based statistical analysis and data visualization.

## Structure

```
frontend-web/
├── app/          # Next.js app directory (pages and routing)
├── components/   # Reusable UI components
├── lib/          # Library configurations and utilities
└── styles/       # Global styles and themes
```

## Key Components

### App (`/app`)
Next.js App Router directory containing:
- Page components
- Route handling
- Layout components
- API route handlers

### Components (`/components`)
Reusable UI components organized by feature:
- Layout components
- Data visualization components
- Form components
- UI primitives (buttons, inputs, etc.)
- Statistical chart components

### Lib (`/lib`)
Library configurations and utilities:
- API client configuration
- State management (Zustand/Redux)
- Utility functions
- Custom hooks
- Third-party library configurations

### Styles (`/styles`)
Global styling and theme configuration:
- Global CSS files
- Tailwind configuration
- Theme variables
- Styled component definitions
- CSS reset and base styles

## Running the Web App

### Development
```bash
npm run dev
```
Starts the development server at http://localhost:3000

### Production Build
```bash
npm run build
npm run start
```
Builds and starts the production server.

### Testing
```bash
npm test
```
Runs the test suite with Jest and React Testing Library.

## Features

- **Statistical Analysis Interface**: Interactive forms and dashboards
- **Data Visualization**: Charts, graphs, and statistical plots
- **Real-time Updates**: Live data updates via WebSocket/SSE
- **Responsive Design**: Mobile-friendly responsive layouts
- **Dark/Light Mode**: Theme switching capability
- **Data Export**: Download results in various formats

## Technologies Used

- Next.js (React framework)
- TypeScript
- Tailwind CSS
- Chart.js/Recharts (visualization)
- React Query (data fetching)
- State management library
- Testing libraries (Jest, Testing Library)

## Environment Variables

Create a `.env.local` file in this directory with:

```
NEXT_PUBLIC_API_URL=http://localhost:3001
NEXT_PUBLIC_APP_NAME=StatW
```

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm test` - Run tests
- `npm run lint` - Run ESLint
- `npm run type-check` - Run TypeScript type checking
