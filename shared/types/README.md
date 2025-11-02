# Types Directory

Contains TypeScript type definitions shared across all applications in the StatW monorepo.

## Structure

```
types/
├── api/            # API-related types
├── domain/         # Business domain types
├── utils/          # Utility types
├── models/         # Data model types
└── index.ts        # Main export file
```

## Contents

### API (`/api`)
Types related to API communication and data exchange.

#### Request Types
```typescript
// Request payloads
interface AnalysisRequest {
  id: string;
  type: AnalysisType;
  parameters: Record<string, any>;
  dataSource: string;
}

// Query parameters
interface ApiQueryParams {
  page?: number;
  limit?: number;
  sortBy?: string;
  filter?: Record<string, any>;
}
```

#### Response Types
```typescript
// Standard API response
interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  errors?: string[];
  pagination?: PaginationInfo;
}

// Error responses
interface ApiError {
  code: string;
  message: string;
  details?: Record<string, any>;
}
```

### Domain (`/domain`)
Types representing business domain entities and concepts.

#### User Types
```typescript
interface User {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  preferences: UserPreferences;
  createdAt: Date;
  updatedAt: Date;
}

type UserRole = 'admin' | 'analyst' | 'viewer';
```

#### Analysis Types
```typescript
interface Analysis {
  id: string;
  userId: string;
  type: AnalysisType;
  status: AnalysisStatus;
  parameters: AnalysisParameters;
  results?: AnalysisResults;
  createdAt: Date;
  completedAt?: Date;
}

type AnalysisType = 'descriptive' | 'inferential' | 'predictive' | 'regression';
type AnalysisStatus = 'pending' | 'running' | 'completed' | 'failed';
```

### Utils (`/utils`)
Utility types for common TypeScript patterns.

#### Generic Utility Types
```typescript
// Optional fields
type Partial<T> = {
  [P in keyof T]?: T[P];
};

// Required fields
type Required<T> = {
  [P in keyof T]-?: T[P];
};

// Readonly
type Readonly<T> = {
  readonly [P in keyof T]: T[P];
};
```

#### Conditional Types
```typescript
// Extract specific type
type ExtractArrayType<T> = T extends (infer U)[] ? U : never;

// Narrow type based on condition
type IsString<T> = T extends string ? true : false;
```

### Models (`/models`)
Types representing data models and database entities.

#### Database Models
```typescript
interface DatabaseModel {
  id: string;
  createdAt: Date;
  updatedAt: Date;
}

interface UserModel extends DatabaseModel {
  email: string;
  passwordHash: string;
  name: string;
  role: UserRole;
}
```

## Usage

Import types in applications:

### Backend
```typescript
import { User, Analysis, ApiResponse } from '@statw/shared/types';
```

### Frontend Web
```typescript
import { User, Analysis, ApiResponse } from '@/types';
```

### Frontend Mobile
```typescript
import { User, Analysis, ApiResponse } from '../../shared/types';
```

## Type Safety Benefits

### Compile-Time Checking
- Catch errors during development
- IntelliSense support
- Refactoring safety
- Better documentation

### Consistency
- Single source of truth
- Consistent interfaces across apps
- Easy updates and maintenance
- Type validation

### IDE Support
- Auto-completion
- Type hints
- Error highlighting
- Quick fixes

## Best Practices

### Naming Conventions
- Use PascalCase for interfaces
- Use camelCase for properties
- Use descriptive names
- Follow consistent patterns

### Organization
- Group related types
- Export from index files
- Document complex types
- Keep types focused

### Type Design
- Make types as specific as possible
- Use union types for enums
- Prefer interfaces for objects
- Use generics for reusable types

### Documentation
```typescript
/**
 * Represents a statistical analysis request
 */
interface AnalysisRequest {
  /** Unique identifier for the request */
  id: string;
  
  /** Type of analysis to perform */
  type: AnalysisType;
  
  /** Parameters for the analysis */
  parameters: AnalysisParameters;
}
```

## Type Evolution

### Versioning
- Track breaking changes
- Version shared types
- Deprecate old types
- Document migration paths

### Backward Compatibility
- Support older type versions
- Provide migration utilities
- Maintain type aliases
- Gradual deprecation

## Testing Types

### Type Tests
```typescript
// type.test.ts
import { expectType } from 'tsd';

expectType<User>({
  id: '1',
  email: 'user@example.com',
  name: 'Test User',
  role: 'viewer',
  preferences: {},
  createdAt: new Date(),
  updatedAt: new Date(),
});
```
