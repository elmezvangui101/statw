# StatW - Statistical Analysis Platform

StatW is a comprehensive monorepo containing multiple applications for statistical analysis and data visualization.

## Project Structure

```
statw/
├── backend/              # Backend API and services
│   ├── app/             # Main application code
│   │   ├── api/         # API routes and controllers
│   │   ├── models/      # Data models
│   │   ├── services/    # Business logic services
│   │   ├── data_pipeline/ # Data processing pipelines
│   │   └── utils/       # Utility functions
│   └── tests/           # Backend tests
│
├── frontend-web/        # Web application (React/Next.js)
│   ├── app/             # Application pages and routing
│   ├── components/      # Reusable UI components
│   ├── lib/             # Library configurations
│   └── styles/          # Global styles and themes
│
├── frontend-mobile/     # Mobile application (React Native)
│   └── src/             # Mobile app source code
│       ├── screens/     # Screen components
│       ├── components/  # Mobile UI components
│       ├── navigation/  # Navigation configuration
│       └── services/    # Mobile-specific services
│
└── shared/              # Shared code across all applications
    ├── types/           # TypeScript type definitions
    └── constants/       # Shared constants
```

## Getting Started

### Prerequisites

- Node.js (v16 or higher)
- npm or yarn
- [Additional backend requirements as needed]

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd statw
```

2. Install dependencies for all packages:
```bash
# Install root dependencies
npm install

# Install backend dependencies
cd backend
npm install
cd ..

# Install web frontend dependencies
cd frontend-web
npm install
cd ..

# Install mobile frontend dependencies
cd frontend-mobile
npm install
cd ..
```

### Running the Applications

#### Backend
```bash
cd backend
npm run dev
# Backend runs on http://localhost:3001
```

#### Frontend Web
```bash
cd frontend-web
npm run dev
# Web app runs on http://localhost:3000
```

#### Frontend Mobile
```bash
cd frontend-mobile
npm start
# Use Expo Go app to scan QR code
```

### Development

Each application has its own development environment. Make sure to run all three components for full functionality:

1. Start the backend server
2. Start the web frontend
3. Start the mobile frontend (for mobile testing)

### Building for Production

#### Backend
```bash
cd backend
npm run build
npm start
```

#### Frontend Web
```bash
cd frontend-web
npm run build
npm run start
```

#### Frontend Mobile
```bash
cd frontend-mobile
npm run build
```

### Testing

Run tests for each component:

```bash
# Backend tests
cd backend && npm test

# Frontend web tests
cd frontend-web && npm test

# Frontend mobile tests
cd frontend-mobile && npm test
```

### Shared Code

Code in the `shared/` directory is available to all applications. When updating shared code:

1. Update types in `shared/types/`
2. Update constants in `shared/constants/`
3. Rebuild affected applications

## Contributing

1. Create feature branches from `main`
2. Follow the existing code structure
3. Update tests for new features
4. Submit pull requests for review

## Architecture Overview

- **Backend**: RESTful API for data processing and analysis
- **Frontend Web**: Browser-based interface for complex data visualization
- **Frontend Mobile**: Mobile app for on-the-go data access
- **Shared**: Common types and utilities for consistency across platforms
