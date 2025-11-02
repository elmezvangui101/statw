# Frontend Web - Directory Structure Guide

This document outlines the recommended directory structure for the frontend-web application.

## Project Root Structure

```
frontend-web/
├── public/                    # Static assets (images, icons, fonts)
│   ├── images/
│   ├── icons/
│   └── favicon.ico
├── src/                       # Source code
│   ├── app/                   # Next.js 14 App Router
│   ├── components/            # Reusable UI components
│   ├── hooks/                 # Custom React hooks
│   ├── lib/                   # Utility libraries and configurations
│   ├── types/                 # TypeScript type definitions
│   ├── styles/                # Additional styles
│   └── utils/                 # Helper functions
├── tests/                     # Test files and configurations
│   ├── __mocks__/            # Mock files for tests
│   └── setup/                # Test setup files
├── .env.example              # Environment variables template
├── .eslintrc.json            # ESLint configuration
├── .gitignore                # Git ignore rules
├── .prettierrc               # Prettier configuration
├── jest.config.js            # Jest configuration
├── jest.setup.js             # Jest setup file
├── next.config.js            # Next.js configuration
├── package.json              # Project dependencies and scripts
├── postcss.config.js         # PostCSS configuration
├── tailwind.config.js        # TailwindCSS configuration
├── tsconfig.json             # TypeScript configuration
└── README.md                 # Project documentation
```

## Detailed Directory Structure

### `/src/app/` - Next.js 14 App Router

The `app` directory contains all routes and layouts using Next.js 14's App Router.

```
src/app/
├── globals.css               # Global styles with Tailwind and CSS variables
├── layout.tsx                # Root layout component
├── page.tsx                  # Home page (/)
├── loading.tsx               # Loading UI for page transitions
├── not-found.tsx             # 404 page
├── error.tsx                 # Error boundary
├── providers.tsx             # Context providers (QueryClient, Theme, etc.)
├── api/                      # API routes (if using)
│   └── health/
│       └── route.ts          # Health check endpoint
└── (auth)/                   # Route group for auth pages
    ├── login/
    │   └── page.tsx          # Login page
    ├── register/
    │   └── page.tsx          # Registration page
    └── layout.tsx            # Auth layout
```

### `/src/components/` - Reusable UI Components

Organize components by feature and type.

```
src/components/
├── ui/                       # Base UI components
│   ├── button.tsx            # Button component
│   ├── input.tsx             # Input component
│   ├── card.tsx              # Card component
│   ├── modal.tsx             # Modal/Dialog component
│   ├── dropdown-menu.tsx     # Dropdown menu
│   ├── navigation-menu.tsx   # Navigation menu
│   └── index.ts              # Barrel export
├── forms/                    # Form-specific components
│   ├── login-form.tsx        # Login form
│   ├── contact-form.tsx      # Contact form
│   └── form-field.tsx        # Reusable form field
├── layout/                   # Layout components
│   ├── header.tsx            # Site header
│   ├── footer.tsx            # Site footer
│   ├── sidebar.tsx           # Sidebar navigation
│   └── navbar.tsx            # Navigation bar
├── charts/                   # Data visualization components
│   ├── line-chart.tsx        # Line chart component
│   ├── bar-chart.tsx         # Bar chart component
│   └── pie-chart.tsx         # Pie chart component
├── dashboard/                # Dashboard-specific components
│   ├── dashboard-card.tsx    # Dashboard card
│   ├── metrics-grid.tsx      # Metrics grid
│   └── recent-activity.tsx   # Recent activity widget
└── common/                   # Shared components
    ├── loading-spinner.tsx   # Loading spinner
    ├── empty-state.tsx       # Empty state component
    └── page-header.tsx       # Page header
```

### `/src/hooks/` - Custom React Hooks

Custom hooks for common functionality.

```
src/hooks/
├── useAuth.ts                # Authentication hook
├── useLocalStorage.ts        # Local storage hook
├── useDebounce.ts            # Debounce hook
├── useMediaQuery.ts          # Media query hook
├── useIntersectionObserver.ts # Intersection observer hook
└── api/                      # API-related hooks
    ├── useUsers.ts           # Users data hook
    ├── useProjects.ts        # Projects data hook
    └── useMutations.ts       # Data mutation hooks
```

### `/src/lib/` - Utility Libraries and Configurations

Libraries, configurations, and utilities.

```
src/lib/
├── supabase.ts               # Supabase client configuration
├── utils.ts                  # Utility functions (cn, clsx, etc.)
├── constants.ts              # Application constants
├── stores/                   # Zustand stores
│   ├── auth-store.ts         # Authentication store
│   ├── theme-store.ts        # Theme store
│   └── ui-store.ts           # UI state store
├── validations/              # Zod schemas
│   ├── auth.ts               # Authentication schemas
│   └── user.ts               # User schemas
├── api/                      # API configurations
│   ├── client.ts             # HTTP client (Axios)
│   └── interceptors.ts       # Request/response interceptors
└── config/                   # Configuration files
    ├── app.ts                # App configuration
    └── features.ts           # Feature flags
```

### `/src/types/` - TypeScript Type Definitions

Type definitions for the application.

```
src/types/
├── index.ts                  # Global type definitions
├── auth.ts                   # Authentication types
├── user.ts                   # User types
├── api.ts                    # API response types
├── component.ts              # Component prop types
└── next.ts                   # Next.js specific types
```

### `/src/styles/` - Additional Styles

Additional styling files if needed.

```
src/styles/
├── components/               # Component-specific styles
│   ├── button.css           # Button styles
│   └── chart.css            # Chart styles
└── utils.css                # Utility classes
```

### `/src/utils/` - Helper Functions

Utility functions and helpers.

```
src/utils/
├── date.ts                   # Date manipulation utilities
├── format.ts                 # Formatting utilities
├── validation.ts             # Validation utilities
└── calculations.ts           # Business logic calculations
```

### `/tests/` - Test Files and Configurations

Test files organized by the same structure as source code.

```
tests/
├── __mocks__/               # Mock files
│   ├── next/router.ts       # Next.js router mock
│   └── supabase.ts          # Supabase mock
├── setup/                   # Test setup files
│   └── test-utils.tsx       # Test utilities
├── components/              # Component tests
│   ├── button.test.tsx      # Button component tests
│   └── forms/
│       └── login-form.test.tsx # Login form tests
├── hooks/                   # Hook tests
│   ├── useAuth.test.ts      # useAuth hook tests
│   └── useLocalStorage.test.ts # useLocalStorage tests
├── utils/                   # Utility tests
│   ├── date.test.ts         # Date utility tests
│   └── format.test.ts       # Format utility tests
└── integration/             # Integration tests
    └── auth-flow.test.tsx   # Authentication flow tests
```

## Naming Conventions

### Files and Directories

- Use **kebab-case** for file names: `login-form.tsx`
- Use **camelCase** for variables and functions: `getUserData`
- Use **PascalCase** for components and types: `LoginForm`, `UserType`
- Use **UPPER_SNAKE_CASE** for constants: `MAX_RETRY_COUNT`

### Components

```typescript
// Component file structure
export function ComponentName() {
  return <div>...</div>;
}

// With props
interface ComponentNameProps {
  title: string;
  onClick: () => void;
}

export function ComponentName({ title, onClick }: ComponentNameProps) {
  return <div onClick={onClick}>{title}</div>;
}
```

### Hooks

```typescript
// Custom hook file structure
export function useHookName() {
  // Hook logic
  return {
    data,
    loading,
    error,
  };
}
```

### Stores (Zustand)

```typescript
// Store file structure
interface StoreName {
  state: StateType;
  actions: ActionType;
}

export const useStoreName = create<StoreName>((set) => ({
  state: initialState,
  actions: {
    updateState: (newState) => set({ state: newState }),
  },
}));
```

## Best Practices

### File Organization

1. **Barrel Exports**: Use `index.ts` files for clean imports
2. **Co-location**: Keep tests and components in the same directory
3. **Grouping**: Group related files together
4. **Depth**: Keep directory depth reasonable (max 4-5 levels)

### Import Conventions

```typescript
// Relative imports (same or parent directory)
import { Component } from './Component';
import { utils } from '../utils';

// Absolute imports (using path aliases from tsconfig.json)
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { supabase } from '@/lib/supabase';
```

### Code Organization

1. **Single Responsibility**: Each file should have one clear purpose
2. **Consistent Patterns**: Follow established patterns across the codebase
3. **Clear Names**: Use descriptive names for files, variables, and functions
4. **Documentation**: Add JSDoc comments for complex functions and components

## Example Component Structure

```
src/components/ui/button/
├── button.tsx                # Main component
├── button.test.tsx           # Component tests
├── button.stories.tsx        # Storybook stories (if using)
└── index.ts                  # Barrel export
```

This structure promotes:
- **Scalability**: Easy to add new features
- **Maintainability**: Clear organization and separation of concerns
- **Team Collaboration**: Consistent structure across the team
- **Developer Experience**: Easy to find and modify code
- **Testing**: Clear test organization and coverage

## Growth Considerations

As the project grows, consider:

1. **Module Federation**: For very large applications
2. **Domain-Driven Structure**: Organize by business domain
3. **Micro-frontends**: For team-scale applications
4. **Package Structure**: Extract shared code to packages

This structure is designed to scale from a small project to a medium-large application while maintaining clarity and performance.
