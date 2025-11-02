# Components Directory

Contains reusable UI components for the web application.

## Structure

```
components/
├── ui/             # Base UI components
├── forms/          # Form components
├── charts/         # Data visualization components
├── layout/         # Layout components
└── features/       # Feature-specific components
```

## Contents

### UI (`/ui`)
Base UI components following design system.
- Buttons (various styles)
- Input fields
- Select dropdowns
- Checkboxes and radio buttons
- Modal dialogs
- Tooltips and popovers
- Cards and containers

### Forms (`/forms`)
Form-related components and patterns.
- Form wrappers
- Field components
- Validation displays
- Multi-step forms
- Form sections

### Charts (`/charts`)
Data visualization components.
- Bar charts
- Line charts
- Pie charts
- Scatter plots
- Histograms
- Statistical plots
- Interactive charts

### Layout (`/layout`)
Layout and structure components.
- Header/Navigation
- Sidebar
- Footer
- Grid systems
- Container components
- Responsive layouts

### Features (`/features`)
Feature-specific component collections.
- Authentication components
- Dashboard widgets
- Analysis setup forms
- Results displays
- User profile components

## Component Design

### Props Interface
All components have well-defined TypeScript interfaces:
```typescript
interface ComponentProps {
  // Required props
  // Optional props with defaults
  // Event handlers
}
```

### Styling
Components use:
- Tailwind CSS classes
- CSS modules (when needed)
- Styled components (if applicable)
- Design system tokens

### Accessibility
Components follow WCAG guidelines:
- Semantic HTML
- ARIA labels and roles
- Keyboard navigation
- Screen reader support
- Color contrast compliance

## Usage

Import components from their respective directories:
```typescript
import { Button } from '@/components/ui/button';
import { Chart } from '@/components/charts/chart';
import { Dashboard } from '@/components/features/dashboard';
```

## Best Practices

- Keep components focused and reusable
- Use composition over inheritance
- Implement proper TypeScript types
- Follow design system guidelines
- Include JSDoc documentation
- Write unit tests for components
- Make components responsive
- Optimize for performance

## Storybook Integration

Components can be documented and tested with Storybook:
```bash
npm run storybook
```

This provides:
- Component documentation
- Interactive component testing
- Visual regression testing
- Design system reference
