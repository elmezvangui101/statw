# Frontend Web - StatW

A modern Next.js 14 frontend application with TypeScript, TailwindCSS, and best practices for building scalable web applications.

## Features

- **Next.js 14** with App Router
- **TypeScript** for type safety
- **TailwindCSS** for styling with custom design system
- **Recharts** for data visualization
- **Supabase** for authentication and database
- **Zustand** for state management
- **React Hook Form** with Zod validation for form handling
- **Headless UI** for accessible UI components
- **Jest** and **React Testing Library** for testing
- **ESLint** and **Prettier** for code quality
- **Modern HTTP client** with Axios
- **Date handling** with date-fns
- **Utility libraries** with lodash

## Project Structure

```
frontend-web/
├── src/
│   ├── app/                    # Next.js 14 App Router
│   │   ├── globals.css         # Global styles with CSS variables
│   │   ├── layout.tsx          # Root layout component
│   │   ├── page.tsx            # Home page
│   │   └── providers.tsx       # Context providers
│   ├── components/             # Reusable UI components
│   │   ├── ui/                 # Base UI components
│   │   ├── forms/              # Form components
│   │   └── layout/             # Layout components
│   ├── hooks/                  # Custom React hooks
│   ├── lib/                    # Utility libraries
│   │   ├── supabase.ts         # Supabase client configuration
│   │   ├── utils.ts            # Utility functions (cn, clsx, etc.)
│   │   ├── stores/             # Zustand stores
│   │   └── constants.ts        # Application constants
│   ├── types/                  # TypeScript type definitions
│   ├── styles/                 # Additional styles
│   └── utils/                  # Helper functions
├── public/                     # Static assets
├── tests/                      # Test files
├── jest.config.js              # Jest configuration
├── jest.setup.js               # Jest setup file
├── tailwind.config.js          # TailwindCSS configuration
├── tsconfig.json               # TypeScript configuration
├── next.config.js              # Next.js configuration
├── .eslintrc.json              # ESLint configuration
├── .prettierrc                 # Prettier configuration
├── postcss.config.js           # PostCSS configuration
└── .env.example                # Environment variables template
```

## Getting Started

### Prerequisites

- Node.js 18.0.0 or higher
- npm 9.0.0 or higher
- Git

### Installation

1. Navigate to the frontend-web directory:
```bash
cd frontend-web
```

2. Install dependencies:
```bash
npm install
```

3. Set up environment variables:
```bash
cp .env.example .env.local
```

4. Edit `.env.local` with your configuration values:
   - Add your Supabase URL and keys
   - Configure any other environment variables as needed

5. Run the development server:
```bash
npm run dev
```

6. Open [http://localhost:3000](http://localhost:3000) in your browser.

### Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint
- `npm run type-check` - Run TypeScript type checking
- `npm run test` - Run tests
- `npm run test:watch` - Run tests in watch mode
- `npm run test:coverage` - Run tests with coverage report
- `npm run format` - Format code with Prettier
- `npm run format:check` - Check code formatting
- `npm run clean` - Clean build artifacts

## Core Technologies

### Authentication & Database
- **Supabase**: Open-source Firebase alternative
  - Authentication with row-level security
  - PostgreSQL database
  - Real-time subscriptions
  - File storage

### State Management
- **Zustand**: Lightweight state management
  - Simple API with TypeScript support
  - No boilerplate or provider required
  - Small bundle size

### Form Handling
- **React Hook Form**: Performant forms with easy validation
- **Zod**: TypeScript-first schema validation
- **@hookform/resolvers**: Zod integration for React Hook Form

### UI Components
- **Headless UI**: Unstyled, fully accessible UI components
- **TailwindCSS**: Utility-first CSS framework
- **Heroicons**: Beautiful hand-crafted SVG icons

### Data Visualization
- **Recharts**: Composable charting library for React

### Testing
- **Jest**: JavaScript testing framework
- **React Testing Library**: Testing utilities for React components
- **Jest DOM**: Custom Jest matchers for DOM elements

### Code Quality
- **ESLint**: Code linter with TypeScript support
- **Prettier**: Code formatter with TailwindCSS plugin
- **TypeScript**: Static type checking

## Configuration Details

### Supabase Setup

1. Create a new project at [supabase.com](https://supabase.com)
2. Copy your project URL and anon key
3. Add them to your `.env.local` file:
```
NEXT_PUBLIC_SUPABASE_URL=your_project_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_anon_key
```
4. The Supabase client is configured in `src/lib/supabase.ts`

### TailwindCSS Configuration

The project uses an extended TailwindCSS configuration with:
- Custom CSS variables for theming
- Extended color palette
- Custom spacing and typography scales
- Form and aspect ratio plugins
- Dark mode support
- Animation utilities

### State Management with Zustand

Create stores in `src/lib/stores/`:

```typescript
import { create } from 'zustand';

interface UserStore {
  user: User | null;
  setUser: (user: User | null) => void;
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;
}

export const useUserStore = create<UserStore>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  isLoading: false,
  setIsLoading: (loading) => set({ isLoading: loading }),
}));
```

Use the store in components:

```typescript
import { useUserStore } from '@/lib/stores/userStore';

function UserProfile() {
  const { user, setUser } = useUserStore();
  
  return (
    <div>
      <p>Hello, {user?.name}</p>
    </div>
  );
}
```

## Form Handling with React Hook Form + Zod

```typescript
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const loginSchema = z.object({
  email: z.string().email('Invalid email'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
});

type LoginForm = z.infer<typeof loginSchema>;

export function LoginForm() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginForm) => {
    // Handle form submission
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input
        {...register('email')}
        type="email"
        placeholder="Email"
      />
      {errors.email && <p>{errors.email.message}</p>}
      
      <input
        {...register('password')}
        type="password"
        placeholder="Password"
      />
      {errors.password && <p>{errors.password.message}</p>}
      
      <button type="submit" disabled={isSubmitting}>
        Sign In
      </button>
    </form>
  );
}
```

## Testing

Write tests in the `src/**/__tests__/` directory or alongside your components:

```typescript
// src/components/Button.test.tsx
import { render, screen } from '@testing-library/react';
import { Button } from './Button';

describe('Button', () => {
  it('renders a button with text', () => {
    render(<Button>Click me</Button>);
    expect(screen.getByRole('button', { name: 'Click me' })).toBeInTheDocument();
  });
});
```

Run tests:
```bash
npm run test
npm run test:watch
npm run test:coverage
```

## Environment Variables

Required environment variables in `.env.local`:

```env
# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url_here
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key_here

# Application Configuration
NEXT_PUBLIC_APP_URL=http://localhost:3000
NEXT_PUBLIC_APP_NAME=StatW Frontend

# Optional: Analytics
# NEXT_PUBLIC_GA_ID=your_google_analytics_id_here

# Optional: Error Tracking
# NEXT_PUBLIC_SENTRY_DSN=your_sentry_dsn_here
```

## Deployment

### Vercel (Recommended)

1. Push your code to GitHub
2. Connect your repository to Vercel
3. Add environment variables in Vercel dashboard
4. Deploy automatically on push to main branch

### Other Platforms

The project can be deployed to any platform that supports Next.js:
- Netlify
- AWS Amplify
- Railway
- DigitalOcean App Platform
- Heroku

Build command: `npm run build`
Output directory: `.next`

## Code Quality & Best Practices

### ESLint Rules

The project uses strict ESLint rules:
- TypeScript type checking
- No unused variables
- Consistent code style
- React best practices

### Prettier Configuration

Prettier is configured for:
- TailwindCSS class sorting
- Consistent code formatting
- Proper quote style
- Optimal line width

### Git Hooks

Consider setting up pre-commit hooks:
```bash
npm install --save-dev husky lint-staged
```

## Performance Optimization

- **Next.js Image Optimization**: Use `next/image` for optimized images
- **Code Splitting**: Automatic with Next.js 14
- **Bundle Analysis**: Use `npm run build` and analyze `.next` folder
- **Lazy Loading**: Implement with `next/dynamic` for large components

## Contributing

1. Follow the existing code structure
2. Write tests for new features
3. Run linting and tests before committing
4. Use semantic commit messages
5. Update documentation for new features

## Troubleshooting

### Common Issues

1. **Module not found errors**: Check your import paths and ensure TypeScript paths are correct
2. **TailwindCSS classes not working**: Verify content paths in `tailwind.config.js`
3. **Supabase connection issues**: Check environment variables and network connectivity
4. **Build failures**: Run `npm run type-check` to identify TypeScript errors

### Getting Help

- Check the existing code for examples
- Review the documentation for each technology
- Create issues for bugs or feature requests
