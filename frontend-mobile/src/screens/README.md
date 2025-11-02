# Screens Directory

Contains screen-level components representing full views in the mobile application.

## Structure

```
screens/
├── auth/           # Authentication screens
├── dashboard/      # Dashboard and home screens
├── analysis/       # Analysis setup and results screens
├── profile/        # User profile and settings screens
└── onboarding/     # Onboarding and tutorial screens
```

## Contents

### Auth (`/auth`)
Authentication-related screens.
- Login screen
- Register screen
- Forgot password screen
- Reset password screen
- Biometric authentication screen

### Dashboard (`/dashboard`)
Main application screens.
- Home dashboard
- Statistics overview
- Recent analyses
- Quick actions
- Navigation hub

### Analysis (`/analysis`)
Statistical analysis screens.
- Analysis setup form
- Parameter configuration
- Results visualization
- History of analyses
- Export/share results

### Profile (`/profile`)
User account and settings screens.
- User profile
- App settings
- Preferences
- Help and support
- About screen

### Onboarding (`/onboarding`)
User onboarding flow.
- Welcome screen
- Feature introduction
- Permissions request
- Tutorial walkthrough
- Completion screen

## Screen Architecture

### Component Structure
Each screen follows this pattern:
```typescript
import { View, Text } from 'react-native';
import { ScreenProps } from './types';

export default function ScreenName({ navigation, route }: ScreenProps) {
  return (
    <View>
      {/* Screen content */}
    </View>
  );
}
```

### Props Interface
Standardized props for all screens:
```typescript
interface ScreenProps {
  navigation: NavigationProp<any>;
  route: RouteProp<any, any>;
}
```

## Navigation Integration

Screens are integrated with React Navigation:
- Stack navigator for push/pop navigation
- Tab navigator for bottom navigation
- Drawer navigator for side menu
- Modal screens for overlays

## State Management

Each screen may include:
- Local component state
- Global state integration
- Form state management
- Loading states
- Error handling

## Styling

Screens use consistent styling:
- Platform-specific styles
- Responsive layouts
- Theme integration
- Accessibility features
- Performance optimizations

## Common Features

### Loading States
- Loading indicators
- Skeleton screens
- Progress bars
- Refresh control

### Error Handling
- Error boundaries
- Retry mechanisms
- Fallback UI
- Error reporting

### Data Fetching
- Fetch on mount
- Pull-to-refresh
- Infinite scrolling
- Cached data display

## Best Practices

- Keep screens focused
- Minimize business logic
- Use proper navigation patterns
- Implement accessibility
- Optimize for performance
- Handle edge cases
- Use TypeScript types
- Write unit tests

## Screen Lifecycle

React Native lifecycle methods:
- `componentDidMount` - Initialize data
- `componentWillUnmount` - Cleanup
- `componentDidUpdate` - React to changes
- Focus events - Update on navigation
