# App Directory (Web)

Next.js App Router directory containing pages, layouts, and routing configuration.

## Structure

```
app/
├── (auth)/         # Auth-related pages (grouped routes)
├── (dashboard)/    # Dashboard pages
├── api/            # API route handlers
├── globals.css     # Global styles
├── layout.tsx      # Root layout component
├── page.tsx        # Home page
└── loading.tsx     # Global loading UI
```

## Contents

### Route Groups
Parentheses-based directory names for route organization without affecting URL structure:
- `(auth)` - Authentication pages
- `(dashboard)` - Dashboard and app pages
- `(public)` - Public-facing pages

### API Routes (`/api`)
API endpoints handled by Next.js.
- Route handlers for GET, POST, PUT, DELETE
- Middleware integration
- Request/response processing

### Layout Files
Layout components for different route groups.
- Root layout (app/layout.tsx)
- Group layouts (app/(group)/layout.tsx)
- Nested layouts

### Page Components
Page-level React components for each route.
- Static pages
- Dynamic pages
- Server components
- Client components

### Special Files
Next.js special files with specific purposes:
- `layout.tsx` - Layout wrapper
- `page.tsx` - Page component
- `loading.tsx` - Loading state
- `error.tsx` - Error boundary
- `not-found.tsx` - 404 page

## Usage

This directory uses the Next.js 13+ App Router for:
- File-based routing
- Server and client components
- Nested layouts
- Route groups
- Loading and error states

## Best Practices

- Use server components by default
- Mark client components with "use client"
- Implement proper error boundaries
- Use loading states for slow operations
- Optimize for Core Web Vitals
