# Frontend Mobile - React Native Application

A comprehensive React Native mobile application built with TypeScript, featuring modern development practices, comprehensive testing setup, and production-ready configurations.

## 🚀 Features

- **React Native 0.72+** with TypeScript support
- **React 18+** with modern hooks and features
- **Navigation** with React Navigation 6+ (Stack, Tab, Drawer)
- **State Management** with Zustand for simple and efficient state handling
- **HTTP Client** with Axios for API requests
- **Form Handling** with React Hook Form for optimized forms
- **Authentication** with Supabase and Clerk React Native SDK support
- **UI Components** with React Native Elements for consistent design
- **Data Visualization** with Victory Native for charts and graphs
- **Gesture Handling** with react-native-gesture-handler
- **Loading States** with React Native Skeleton placeholder
- **Platform-Specific Libraries** for enhanced functionality

## 📦 Core Dependencies

### Navigation
- `@react-navigation/native` - Core navigation library
- `@react-navigation/native-stack` - Stack navigation
- `@react-navigation/bottom-tabs` - Bottom tab navigation
- `@react-navigation/drawer` - Drawer navigation

### State Management
- `zustand` - Lightweight state management
- `@react-native-async-storage/async-storage` - Async storage

### HTTP Client
- `axios` - HTTP client with interceptors support
- `react-native-axios` - React Native specific axios setup

### Forms
- `react-hook-form` - Performant forms with minimal re-renders

### Authentication
- `@clerk/clerk-react-native` - Clerk authentication
- `@supabase/supabase-js` - Supabase client

### UI & Design
- `react-native-elements` - UI component library
- `react-native-vector-icons` - Icon library
- `react-native-linear-gradient` - Gradient backgrounds
- `react-native-safe-area-context` - Safe area handling
- `react-native-status-bar-height` - Status bar utilities

### Visualization
- `victory-native` - Chart and graph components

### Utilities
- `react-native-image-picker` - Image selection and capture
- `react-native-permissions` - Permission management
- `react-native-keychain` - Secure key storage

## 🛠 Development Tools

### Testing
- **Jest** - Testing framework
- **React Native Testing Library** - Testing utilities for React Native
- **@testing-library/react-native** - Additional testing utilities

### Code Quality
- **TypeScript** - Type checking and better development experience
- **ESLint** - Code linting with React Native specific rules
- **Prettier** - Code formatting with React Native configuration

### Build Tools
- **Metro** - Bundler with TypeScript support
- **Babel** - JavaScript compiler with TypeScript and React Native presets

## 📱 Scripts

### Development
```bash
# Start Metro bundler
npm start

# Run on iOS
npm run ios

# Run on Android
npm run android

# Clean Metro cache
npm run clean:metro
```

### Testing
```bash
# Run tests
npm test

# Run tests in watch mode
npm run test:watch

# Run tests with coverage
npm run test:coverage
```

### Code Quality
```bash
# Run ESLint
npm run lint

# Fix ESLint issues
npm run lint:fix

# Format code with Prettier
npm run format

# Type check
npm run type-check
```

### Building & Deployment
```bash
# Clean project
npm run clean

# Clean iOS
npm run clean:ios

# Clean Android
npm run clean:android

# iOS build
npm run ios:build

# Android build
npm run android:build

# Bundle for iOS
npm run bundle:ios

# Bundle for Android
npm run bundle:android

# Install iOS pods
npm run pods
```

### Utilities
```bash
# React Native doctor
npm run doctor

# Debug logs
npm run debug
```

## 🏗 Project Structure

```
frontend-mobile/
├── src/
│   ├── components/          # Reusable UI components
│   ├── screens/            # Screen components
│   ├── navigation/         # Navigation configuration
│   ├── services/           # API services and utilities
│   ├── utils/              # Helper functions
│   ├── hooks/              # Custom React hooks
│   ├── types/              # TypeScript type definitions
│   ├── constants/          # App constants
│   └── assets/             # Static assets (images, fonts, etc.)
├── android/                # Android native code
├── ios/                    # iOS native code
├── __tests__/              # Test files
├── babel.config.js         # Babel configuration
├── metro.config.js         # Metro bundler configuration
├── react-native.config.js  # React Native CLI configuration
├── tsconfig.json           # TypeScript configuration
├── jest.config.js          # Jest testing configuration
├── jest.setup.js           # Jest setup file
├── .eslintrc.js            # ESLint configuration
├── .prettierrc             # Prettier configuration
└── package.json            # Dependencies and scripts
```

## 🔧 Configuration Files

### TypeScript (tsconfig.json)
- Extends React Native TypeScript config
- Path aliases configured for clean imports
- Strict mode enabled for better type safety

### ESLint (.eslintrc.js)
- React Native specific rules
- TypeScript support
- Prettier integration

### Prettier (.prettierrc)
- Code formatting for React Native
- File-specific configurations
- Import ordering rules

### Jest (jest.config.js)
- React Native testing setup
- Coverage thresholds
- Mock configurations

### Babel (babel.config.js)
- TypeScript support
- React Native specific transformations
- Development and production optimizations

### Metro (metro.config.js)
- TypeScript support
- Asset handling
- Symlink resolution

## 🧪 Testing

The project includes comprehensive testing setup:

- **Unit Tests**: Component and utility testing
- **Integration Tests**: Feature testing
- **Type Testing**: TypeScript type checking
- **Coverage Reports**: HTML and LCOV reports

### Test Structure
- Component tests with React Native Testing Library
- Service tests with mocked dependencies
- Hook tests with custom testing utilities
- E2E tests (configurable with Detox)

## 🚀 Getting Started

1. **Install Dependencies**
   ```bash
   npm install
   ```

2. **Setup iOS**
   ```bash
   cd ios && pod install && cd ..
   npm run ios
   ```

3. **Setup Android**
   ```bash
   npm run android
   ```

4. **Start Development**
   ```bash
   npm start
   ```

## 📚 Key Features Usage

### Navigation Setup
```typescript
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';

const Stack = createNativeStackNavigator();

function App() {
  return (
    <NavigationContainer>
      <Stack.Navigator>
        <Stack.Screen name="Home" component={HomeScreen} />
      </Stack.Navigator>
    </NavigationContainer>
  );
}
```

### State Management with Zustand
```typescript
import { create } from 'zustand';

interface Store {
  count: number;
  increment: () => void;
}

const useStore = create<Store>((set) => ({
  count: 0,
  increment: () => set((state) => ({ count: state.count + 1 })),
}));
```

### Form Handling with React Hook Form
```typescript
import { useForm } from 'react-hook-form';

function MyForm() {
  const { register, handleSubmit, formState: { errors } } = useForm();
  
  const onSubmit = (data: any) => console.log(data);
  
  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register("firstName")} />
      {errors.firstName && <span>This field is required</span>}
      <input type="submit" />
    </form>
  );
}
```

### API Service with Axios
```typescript
import axios from 'axios';

const api = axios.create({
  baseURL: 'https://api.example.com',
});

export const userService = {
  getUser: (id: string) => api.get(`/users/${id}`),
  updateUser: (id: string, data: any) => api.put(`/users/${id}`, data),
};
```

## 🔐 Authentication

### Supabase Setup
```typescript
import { createClient } from '@supabase/supabase-js';

const supabase = createClient(
  'YOUR_SUPABASE_URL',
  'YOUR_SUPABASE_ANON_KEY'
);
```

### Clerk Setup
```typescript
import { ClerkProvider } from '@clerk/clerk-react-native';

function App() {
  return (
    <ClerkProvider publishableKey="YOUR_CLERK_PUBLISHABLE_KEY">
      {/* Your app components */}
    </ClerkProvider>
  );
}
```

## 📱 Platform-Specific Features

### iOS Setup
- CocoaPods integration
- Native module support
- iOS-specific configurations

### Android Setup
- Gradle build system
- Android native modules
- Platform-specific optimizations

## 🎨 UI Components

The project includes comprehensive UI component setup:
- Consistent design system
- Responsive layouts
- Platform-specific styling
- Accessibility support

## 📊 Performance Optimizations

- **Hermes Engine** enabled for better performance
- **Code splitting** with Metro
- **Bundle optimization** with Metro and Babel
- **Memory management** with proper cleanup
- **Image optimization** with proper loading strategies

## 🔧 Development Tips

1. **Hot Reload**: Use `npm start` for hot reloading during development
2. **Type Checking**: Run `npm run type-check` to verify TypeScript types
3. **Code Quality**: Use `npm run lint:fix` to automatically fix code style issues
4. **Testing**: Write tests for components and utilities
5. **Performance**: Monitor bundle size and optimize imports

## 📈 Monitoring & Analytics

The configuration includes support for:
- Performance monitoring
- Error tracking
- Analytics integration
- Crash reporting

## 🚀 Deployment

### iOS
1. Configure code signing
2. Build for production
3. Archive and distribute via App Store

### Android
1. Generate release APK
2. Configure signing keys
3. Upload to Google Play Store

## 🤝 Contributing

1. Follow the established code style
2. Write tests for new features
3. Update documentation
4. Submit pull requests with clear descriptions

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Check the documentation
- Review the configuration files
- Test in a clean environment
- Use the React Native troubleshooting guides

---

Built with ❤️ using React Native and modern development practices.
