# Navigation Directory

Contains navigation configuration and setup for React Native navigation.

## Structure

```
navigation/
├── stack/          # Stack navigator configs
├── tabs/           # Tab navigator configs
├── drawer/         # Drawer navigator configs
├── types.ts        # TypeScript type definitions
└── index.ts        # Navigation container setup
```

## Contents

### Stack (`/stack`)
Stack navigator configurations.
- Authentication stack
- Main app stack
- Modal stack
- Root stack configuration
- Screen configurations
- Transition presets

### Tabs (`/tab`)
Tab navigator configurations.
- Bottom tab navigator
- Top tab navigator
- Tab bar customization
- Badge configurations
- Icon configurations

### Drawer (`/drawer`)
Drawer navigator configurations.
- Side drawer menu
- Drawer items
- Drawer header/footer
- Gesture configurations

### Types (`types.ts`)
TypeScript type definitions for navigation.
- Navigation prop types
- Route param types
- Screen prop types
- Navigation state types

### Index (`index.ts`)
Main navigation container setup.
- Navigation container
- Navigation theme
- State persistence
- Deep linking
- Navigation listeners

## Navigation Structure

### Authentication Flow
```
Welcome -> Login -> Register -> Forgot Password
    -> Biometric Setup (optional)
    -> Main App (authenticated)
```

### Main App Flow
```
Dashboard (Tab Navigator)
  ├── Home Tab
  ├── Analysis Tab
  ├── History Tab
  ├── Profile Tab

Stack Navigators within tabs:
  ├── Home Stack: Dashboard -> Details
  ├── Analysis Stack: Setup -> Configure -> Results
  ├── History Stack: History -> Details -> Export
  ├── Profile Stack: Profile -> Settings -> About
```

## Navigation Setup

### Navigation Container
```typescript
import { NavigationContainer } from '@react-navigation/native';

export default function App() {
  return (
    <NavigationContainer>
      {/* Navigation trees */}
    </NavigationContainer>
  );
}
```

### Stack Navigator
```typescript
import { createStackNavigator } from '@react-navigation/stack';

const Stack = createStackNavigator();

function AppStack() {
  return (
    <Stack.Navigator>
      <Stack.Screen name="Home" component={HomeScreen} />
      <Stack.Screen name="Details" component={DetailsScreen} />
    </Stack.Navigator>
  );
}
```

### Tab Navigator
```typescript
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';

const Tab = createBottomTabNavigator();

function MainTabs() {
  return (
    <Tab.Navigator>
      <Tab.Screen name="Home" component={HomeScreen} />
      <Tab.Screen name="Analysis" component={AnalysisScreen} />
    </Tab.Navigator>
  );
}
```

## Navigation Types

### Screen Props
```typescript
interface ScreenProps {
  navigation: NavigationProp<any>;
  route: RouteProp<any, any>;
}
```

### Route Params
```typescript
type RootStackParamList = {
  Home: undefined;
  Details: { id: string };
  Analysis: { type: AnalysisType };
};
```

### Navigation Prop
```typescript
type NavigationProps = NativeStackNavigationProp<RootStackParamList>;
```

## Deep Linking

Configure deep linking for:
- Universal links (iOS)
- App links (Android)
- Custom URL schemes
- Navigation from external sources
- Push notification navigation

```typescript
const linking = {
  prefixes: ['statw://', 'https://statw.app'],
  config: {
    screens: {
      Home: 'home',
      Details: 'details/:id',
    },
  },
};
```

## State Persistence

Persist navigation state:
- User preferences
- Last visited screen
- Tab selection
- Stack history

## Navigation Events

Listen to navigation events:
- Focus/blur events
- State changes
- Transition events
- Hardware back button

## Best Practices

### Screen Organization
- Group related screens
- Use proper screen names
- Minimize deep nesting
- Keep navigation logical

### Performance
- Lazy load screens
- Optimize transitions
- Avoid unnecessary renders
- Use proper screen options

### User Experience
- Clear navigation patterns
- Proper back button handling
- Loading states
- Error boundaries
- Smooth transitions

### Security
- Protected routes
- Authentication checks
- Session validation
- Secure navigation

## Navigation Themes

Customize navigation themes:
- Header styles
- Tab bar styles
- Transition animations
- Colors and typography
- Dark mode support
