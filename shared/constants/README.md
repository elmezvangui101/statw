# Constants Directory

Contains shared constants used across all applications in the StatW monorepo.

## Structure

```
constants/
├── api.ts          # API-related constants
├── business.ts     # Business logic constants
├── app.ts          # Application constants
├── validation.ts   # Validation constants
└── index.ts        # Main export file
```

## Contents

### API (`api.ts`)
Constants related to API communication and configuration.

#### Endpoints
```typescript
export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: '/api/auth/login',
    REGISTER: '/api/auth/register',
    LOGOUT: '/api/auth/logout',
    REFRESH: '/api/auth/refresh',
    PROFILE: '/api/auth/profile',
  },
  ANALYSIS: {
    CREATE: '/api/analysis',
    LIST: '/api/analysis',
    GET: '/api/analysis/:id',
    UPDATE: '/api/analysis/:id',
    DELETE: '/api/analysis/:id',
    RESULTS: '/api/analysis/:id/results',
  },
  USERS: {
    LIST: '/api/users',
    GET: '/api/users/:id',
    UPDATE: '/api/users/:id',
    DELETE: '/api/users/:id',
  },
} as const;
```

#### HTTP Configuration
```typescript
export const HTTP_CONFIG = {
  TIMEOUT: 30000, // 30 seconds
  RETRY_COUNT: 3,
  RETRY_DELAY: 1000, // 1 second
  DEFAULT_HEADERS: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
} as const;
```

#### Status Codes
```typescript
export const HTTP_STATUS = {
  OK: 200,
  CREATED: 201,
  NO_CONTENT: 204,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  CONFLICT: 409,
  INTERNAL_SERVER_ERROR: 500,
} as const;
```

### Business (`business.ts`)
Constants representing business logic and domain rules.

#### Analysis Types
```typescript
export const ANALYSIS_TYPES = {
  DESCRIPTIVE: 'descriptive',
  INFERENTIAL: 'inferential',
  PREDICTIVE: 'predictive',
  REGRESSION: 'regression',
} as const;

export const ANALYSIS_LABELS = {
  [ANALYSIS_TYPES.DESCRIPTIVE]: 'Descriptive Analysis',
  [ANALYSIS_TYPES.INFERENTIAL]: 'Inferential Analysis',
  [ANALYSIS_TYPES.PREDICTIVE]: 'Predictive Analysis',
  [ANALYSIS_TYPES.REGRESSION]: 'Regression Analysis',
} as const;
```

#### User Roles
```typescript
export const USER_ROLES = {
  ADMIN: 'admin',
  ANALYST: 'analyst',
  VIEWER: 'viewer',
} as const;

export const ROLE_PERMISSIONS = {
  [USER_ROLES.ADMIN]: ['read', 'write', 'delete', 'manage_users'],
  [USER_ROLES.ANALYST]: ['read', 'write'],
  [USER_ROLES.VIEWER]: ['read'],
} as const;
```

#### Status Values
```typescript
export const ANALYSIS_STATUS = {
  PENDING: 'pending',
  RUNNING: 'running',
  COMPLETED: 'completed',
  FAILED: 'failed',
  CANCELLED: 'cancelled',
} as const;

export const USER_STATUS = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
  SUSPENDED: 'suspended',
} as const;
```

### App (`app.ts`)
Application-level constants and configurations.

#### App Information
```typescript
export const APP_INFO = {
  NAME: 'StatW',
  VERSION: '1.0.0',
  DESCRIPTION: 'Statistical Analysis Platform',
  AUTHOR: 'StatW Team',
  WEBSITE: 'https://statw.app',
  SUPPORT_EMAIL: 'support@statw.app',
} as const;
```

#### Configuration
```typescript
export const APP_CONFIG = {
  DEFAULT_PAGE_SIZE: 20,
  MAX_PAGE_SIZE: 100,
  DEFAULT_LOCALE: 'en-US',
  DEFAULT_TIMEZONE: 'UTC',
  SESSION_TIMEOUT: 3600000, // 1 hour in milliseconds
} as const;
```

#### Feature Flags
```typescript
export const FEATURE_FLAGS = {
  ENABLE_BIOMETRIC_AUTH: true,
  ENABLE_PUSH_NOTIFICATIONS: true,
  ENABLE_OFFLINE_MODE: true,
  ENABLE_DARK_MODE: true,
  ENABLE_ANALYTICS: true,
} as const;
```

### Validation (`validation.ts`)
Constants for validation rules and constraints.

#### Validation Rules
```typescript
export const VALIDATION_RULES = {
  EMAIL: {
    PATTERN: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
    MIN_LENGTH: 5,
    MAX_LENGTH: 254,
  },
  PASSWORD: {
    MIN_LENGTH: 8,
    MAX_LENGTH: 128,
    REQUIRE_UPPERCASE: true,
    REQUIRE_LOWERCASE: true,
    REQUIRE_NUMBERS: true,
    REQUIRE_SYMBOLS: true,
  },
  NAME: {
    MIN_LENGTH: 2,
    MAX_LENGTH: 100,
  },
} as const;
```

#### Limits
```typescript
export const LIMITS = {
  FILE_SIZE: {
    MAX_BYTES: 10485760, // 10MB
    MAX_MB: 10,
  },
  ANALYSIS_DATA: {
    MAX_ROWS: 10000,
    MAX_COLUMNS: 100,
  },
  PAGINATION: {
    MIN_PAGE_SIZE: 1,
    MAX_PAGE_SIZE: 100,
    DEFAULT_PAGE_SIZE: 20,
  },
} as const;
```

## Usage

Import constants in applications:

### Backend
```typescript
import { API_ENDPOINTS, HTTP_STATUS } from '@statw/shared/constants';
import { ANALYSIS_TYPES } from '@statw/shared/constants/business';
```

### Frontend Web
```typescript
import { API_ENDPOINTS, HTTP_STATUS } from '@/constants';
import { ANALYSIS_TYPES } from '@/constants/business';
```

### Frontend Mobile
```typescript
import { API_ENDPOINTS, HTTP_STATUS } from '../../shared/constants';
import { ANALYSIS_TYPES } from '../../shared/constants/business';
```

## Benefits

### Consistency
- Single source of truth
- Consistent values across apps
- Easy updates and maintenance
- Type safety with `as const`

### Maintainability
- Centralized configuration
- Easy to find and update
- Documentation in one place
- Reduced duplication

### Type Safety
- Compile-time checking
- IntelliSense support
- Prevent typos
- Better refactoring

## Best Practices

### Naming Conventions
- Use UPPER_SNAKE_CASE for constants
- Use descriptive names
- Group related constants
- Export from index file

### Organization
```typescript
// Bad
export const STATUS = { ACTIVE: 'active' };

// Good
export const USER_STATUS = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
} as const;
```

### Documentation
```typescript
/**
 * Supported analysis types in the system
 */
export const ANALYSIS_TYPES = {
  DESCRIPTIVE: 'descriptive',
  INFERENTIAL: 'inferential',
} as const;
```

### Readonly
Use `as const` to make objects readonly:
```typescript
export const API_ENDPOINTS = {
  // ... properties
} as const;
```

This prevents accidental modifications and provides better TypeScript inference.

## Environment-Specific Constants

Override constants based on environment:
```typescript
export const CONFIG = {
  API_URL: process.env.API_URL || 'https://api.statw.app',
  ENVIRONMENT: process.env.NODE_ENV || 'development',
} as const;
```
