# Services Directory (Mobile)

Contains mobile-specific services and integrations for the React Native application.

## Structure

```
services/
├── api/            # API client and network services
├── storage/        # Local storage and caching
├── notifications/  # Push notification services
├── auth/           # Authentication services
├── device/         # Device-specific services
└── sync/           # Data synchronization services
```

## Contents

### API (`/api`)
Network and API services.
- HTTP client configuration
- Request interceptors
- Response handling
- Error management
- Retry logic
- Offline queueing
- Network status monitoring

### Storage (`/storage`)
Local storage and caching services.
- AsyncStorage wrapper
- Secure storage (Keychain/Keystore)
- Cache management
- Data persistence
- Storage encryption
- Migration utilities

### Notifications (`/notifications`)
Push notification services.
- FCM (Firebase Cloud Messaging) setup
- APNs (Apple Push Notification service) setup
- Local notifications
- Notification scheduling
- Badge management
- Deep linking from notifications
- Notification action handling

### Auth (`/auth`)
Mobile authentication services.
- Biometric authentication (Face ID/Touch ID)
- Token management
- Session handling
- Login/logout flows
- Authentication state management
- Secure credential storage

### Device (`/device`)
Device-specific services and features.
- Device information
- Platform detection
- App state management
- Device capabilities detection
- Permissions handling
- Battery status
- Network status
- Device orientation

### Sync (`/sync`)
Data synchronization services.
- Offline-first architecture
- Background sync
- Conflict resolution
- Sync status tracking
- Manual sync triggers
- Queue management
- Data integrity checks

## API Service

### HTTP Client
Configured with:
- Base URL configuration
- Authentication headers
- Request/response interceptors
- Error handling
- Timeout settings
- Retry mechanisms

```typescript
import { apiService } from '@/services/api/client';

const data = await apiService.get('/analysis');
```

### Offline Support
- Request queueing
- Background sync
- Offline indicators
- Cached responses
- Network-aware fetching

## Storage Service

### AsyncStorage Wrapper
```typescript
import { storageService } from '@/services/storage';

await storageService.setItem('user', userData);
const userData = await storageService.getItem('user');
```

### Secure Storage
```typescript
import { secureStorage } from '@/services/storage/secure';

// Store sensitive data
await secureStorage.setItem('token', authToken);

// Retrieve with biometric protection
const token = await secureStorage.getItem('token', { requireBiometric: true });
```

## Notifications Service

### Setup
```typescript
import { notificationService } from '@/services/notifications';

// Initialize
await notificationService.initialize();

// Register for push notifications
await notificationService.registerDevice();
```

### Handle Notifications
```typescript
notificationService.onNotification((notification) => {
  // Handle notification
  if (notification.data.type === 'analysis_complete') {
    navigation.navigate('Results', { id: notification.data.analysisId });
  }
});
```

## Authentication Service

### Biometric Auth
```typescript
import { authService } from '@/services/auth';

const isAuthenticated = await authService.authenticateWithBiometric();
```

### Session Management
```typescript
const isLoggedIn = await authService.checkAuthStatus();
await authService.refreshToken();
await authService.logout();
```

## Device Service

### Platform Detection
```typescript
import { deviceService } from '@/services/device';

if (deviceService.isIOS) {
  // iOS-specific code
}

if (deviceService.isAndroid) {
  // Android-specific code
}
```

### Permissions
```typescript
const hasPermission = await deviceService.requestPermission('camera');
```

## Sync Service

### Offline-First
```typescript
import { syncService } from '@/services/sync';

// Check sync status
const status = await syncService.getSyncStatus();

// Trigger manual sync
await syncService.syncNow();

// Listen to sync events
syncService.onSyncComplete((data) => {
  // Update UI with synced data
});
```

## Best Practices

### Error Handling
- Graceful degradation
- User-friendly messages
- Retry mechanisms
- Logging for debugging

### Security
- Encrypt sensitive data
- Use secure storage
- Token rotation
- Biometric protection

### Performance
- Background processing
- Efficient caching
- Minimal API calls
- Optimized sync

### Offline Support
- Queue requests
- Sync when online
- Conflict resolution
- Clear offline indicators

### Battery Optimization
- Minimize background tasks
- Efficient sync intervals
- Reduce network requests
- Proper app state handling
