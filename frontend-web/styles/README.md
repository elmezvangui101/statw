# Styles Directory

Contains global styles, themes, and styling configurations for the web application.

## Structure

```
styles/
├── globals.css     # Global styles
├── components/     # Component-specific styles
├── utilities.css   # Utility classes
├── themes/         # Theme definitions
└── animations/     # Animation definitions
```

## Contents

### Globals (`globals.css`)
Global styles applied across the application.
- CSS reset and normalization
- Base typography
- Global variables
- Root element styles
- Vendor imports

### Components (`components/`)
Component-specific styles.
- Component CSS modules
- Scoped styling
- Component variations
- Responsive styles

### Utilities (`utilities.css`)
Utility-first CSS classes.
- Spacing utilities
- Typography utilities
- Color utilities
- Layout utilities
- Custom utility classes

### Themes (`themes/`)
Theme definitions and configurations.
- Light theme
- Dark theme
- Custom themes
- Theme switching
- CSS custom properties

### Animations (`animations/`)
Animation definitions and keyframes.
- Page transitions
- Micro-interactions
- Loading animations
- Hover effects
- Custom animations

## Styling Approach

### Tailwind CSS
Primary styling framework:
- Utility-first approach
- Custom configuration
- Design system tokens
- Responsive design
- Dark mode support

### CSS Modules
For component-specific styles:
- Scoped styles
- Class name hashing
- Composition
- Better organization

### Styled Components (Optional)
For complex component styling:
- Dynamic styling
- Theme propagation
- CSS-in-JS
- Component composition

## Theme System

### Design Tokens
Define consistent design values:
```css
:root {
  --color-primary: #3b82f6;
  --spacing-unit: 0.25rem;
  --border-radius: 0.375rem;
}
```

### Color System
- Semantic color names
- Consistent palette
- Accessibility compliance
- Dark mode support

### Typography Scale
- Consistent font sizes
- Readable line heights
- Proper font weights
- Responsive typography

## Best Practices

### Organization
- Keep styles modular
- Use consistent naming
- Group related styles
- Document complex styles

### Performance
- Minimize CSS bundle size
- Remove unused styles
- Optimize critical CSS
- Use CSS containment

### Maintainability
- Use design tokens
- Follow conventions
- Keep specificity low
- Use comments effectively

### Accessibility
- Ensure sufficient contrast
- Respect reduced motion
- Focus indicators
- Semantic HTML structure

## Usage

### Global Styles
Import in layout component:
```typescript
import '@/styles/globals.css';
```

### Component Styles
Use CSS modules:
```typescript
import styles from './Component.module.css';
```

### Tailwind Classes
Use utility classes:
```html
<div className="p-4 bg-white rounded-lg shadow">
```

## CSS Architecture

Follows a layered approach:
1. Reset/Normalize
2. Design tokens
3. Base styles
4. Components
5. Utilities
6. Overrides

This ensures consistent styling and maintainability across the application.
