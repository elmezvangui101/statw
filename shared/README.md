# Shared - StatW Shared Code

This directory contains shared code that is used across all applications (backend, web frontend, and mobile frontend) in the StatW monorepo.

## Structure

```
shared/
├── types/         # TypeScript type definitions
└── constants/     # Shared constants
```

## Purpose

The `shared` directory ensures consistency and reduces code duplication across all applications by providing a single source of truth for:
- Type definitions
- Shared constants
- Common utilities
- API schemas
- Business logic constants

## Key Components

### Types (`/types`)
TypeScript type definitions shared across all applications:

#### API Types
- Request/response interfaces
- Error types
- Status codes
- Pagination types

#### Domain Types
- User types
- Statistical analysis types
- Data model types
- Entity interfaces

#### Utility Types
- Generic utility types
- Common helper types
- Configuration types

### Constants (`/constants`)
Shared constants used throughout the application:

#### API Constants
- Endpoint URLs
- HTTP status codes
- Default headers
- Timeout values

#### Business Constants
- Analysis types
- Chart configurations
- Validation rules
- Display formats

#### App Constants
- App version
- Feature flags
- Configuration defaults
- Environment variables

## Usage

### In Backend
```typescript
import { User, AnalysisRequest } from '@statw/shared/types';
import { API_ENDPOINTS } from '@statw/shared/constants';
```

### In Frontend Web
```typescript
import { User, AnalysisRequest } from '../shared/types';
import { API_ENDPOINTS } from '../shared/constants';
```

### In Frontend Mobile
```typescript
import { User, AnalysisRequest } from '../../shared/types';
import { API_ENDPOINTS } from '../../shared/constants';
```

## Best Practices

1. **Version Control**: Update shared types/constants atomically
2. **Breaking Changes**: Document any breaking changes clearly
3. **Type Safety**: Always use TypeScript types from shared
4. **Consistency**: Use shared constants instead of hardcoded values
5. **Documentation**: Keep type and constant documentation up to date

## Building and Distribution

When updating shared code:

1. Update the relevant files in `shared/types/` or `shared/constants/`
2. Rebuild any affected applications
3. Update application dependencies if needed
4. Run type checks in all applications
5. Update documentation if needed

## File Organization

### Types Structure
```
types/
├── api/           # API-related types
├── domain/        # Business domain types
├── utils/         # Utility types
└── index.ts       # Main export file
```

### Constants Structure
```
constants/
├── api.ts         # API constants
├── business.ts    # Business constants
├── app.ts         # Application constants
└── index.ts       # Main export file
```

## Type Safety

All applications should import types and constants from the shared directory to ensure:
- Consistent data structures across platforms
- Compile-time type checking
- Better IDE support and autocomplete
- Reduced runtime errors

## Versioning

Shared code changes should be versioned carefully:
- Minor updates: Additive changes, backward compatible
- Major updates: Breaking changes, require updates in all apps
- Patch updates: Bug fixes, no interface changes

## Example: Adding New Shared Code

1. Define types in `shared/types/`
2. Add constants in `shared/constants/`
3. Update main export files (`index.ts`)
4. Import in each application
5. Test across all platforms
6. Update documentation
