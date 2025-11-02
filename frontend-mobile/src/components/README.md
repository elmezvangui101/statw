# Components Directory (Mobile)

Contains mobile-specific UI components optimized for React Native.

## Structure

```
components/
├── ui/             # Base UI components
├── forms/          # Form components
├── charts/         # Mobile-friendly charts
├── navigation/     # Navigation components
└── layout/         # Layout components
```

## Contents

### UI (`/ui`)
Mobile-optimized UI primitives.
- Buttons (touch-friendly)
- Input fields (mobile keyboards)
- Selects and pickers
- Switches and toggles
- Sliders
- Cards (touch-optimized)
- Modals and sheets
- Toast notifications
- Loading indicators

### Forms (`/forms`)
Mobile form components.
- Form containers
- Input wrappers
- Validation displays
- Multi-step form navigation
- Touch-optimized form controls
- Date/time pickers
- Image pickers
- File upload (if supported)

### Charts (`/charts`)
Mobile-friendly data visualization.
- Responsive charts
- Touch-enabled interactions
- Optimized for small screens
- Gestures support (pinch, zoom)
- Simplified chart types
- Chart legends (mobile layout)
- Real-time data visualization

### Navigation (`/navigation`)
Navigation-related components.
- Header components
- Tab bars
- Drawer menu
- Breadcrumbs
- Back buttons
- Search bars
- Filter buttons

### Layout (`/layout`)
Layout structure components.
- Safe area containers
- Keyboard avoiding views
- Scrollable containers
- Grid systems
- Flex layouts
- Responsive containers
- Status bar components

## Mobile-Specific Features

### Touch Optimization
- Minimum 44pt touch targets
- Proper touch feedback
- Gesture support (swipe, pinch, pan)
- Haptic feedback integration
- Keyboard handling

### Platform Differences
- iOS-specific components
- Android-specific components
- Platform-agnostic components
- Adaptive layouts
- Platform-specific styling

### Performance
- Optimized re-renders
- Image optimization
- Lazy loading
- Memory management
- Smooth animations

## Component Props

Standardized prop interface:
```typescript
interface ComponentProps {
  // Required props
  // Optional with defaults
  // Event handlers
  // Style overrides
  // Accessibility props
}
```

## Platform-Specific Code

Handle platform differences:
```typescript
import { Platform } from 'react-native';

const styles = StyleSheet.create({
  container: {
    ...Platform.select({
      ios: { paddingTop: 20 },
      android: { paddingTop: 10 },
    }),
  },
});
```

## Styling Approach

### StyleSheet
- Create styles using StyleSheet.create
- Reuse style objects
- Optimize performance
- Type-safe styles

### Responsive Design
- Flexible layouts
- Adaptive sizing
- Orientation handling
- Safe area support
- Different screen sizes

### Theming
- Light/dark mode
- Custom themes
- Dynamic colors (iOS 13+)
- System theme detection
- High contrast support

## Accessibility

### WCAG Compliance
- Proper labeling
- Color contrast
- Focus management
- Screen reader support
- VoiceOver (iOS)
- TalkBack (Android)

### Accessibility Props
```typescript
<Component
  accessible={true}
  accessibilityLabel="Button label"
  accessibilityHint="Button description"
  accessibilityRole="button"
/>
```

## Best Practices

### Component Design
- Keep components focused
- Use composition
- Minimize dependencies
- Proper TypeScript types
- Documentation

### Performance
- Optimize re-renders
- Use React.memo when needed
- Avoid unnecessary calculations
- Optimize images
- Use shouldComponentUpdate

### Maintainability
- Consistent patterns
- Reusable components
- Clear naming conventions
- Comment complex logic
- Unit tests

## Animation

Use React Native Reanimated for:
- Smooth animations
- Gesture handling
- Performance optimization
- Cross-platform consistency
- Complex interactions
