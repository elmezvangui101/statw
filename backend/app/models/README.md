# Models Directory

Contains data models, schemas, and database entities for the backend.

## Structure

```
models/
├── schemas/       # Database schemas
├── entities/      # Entity definitions
├── interfaces/    # TypeScript interfaces
└── migrations/    # Database migrations
```

## Contents

### Schemas (`/schemas`)
Database schema definitions and configurations.
- Database table schemas
- Index definitions
- Relationship mappings
- Validation constraints

### Entities (`/entities`)
Business entity definitions.
- User entities
- Analysis entities
- Data entities
- Result entities

### Interfaces (`/interfaces`)
TypeScript interfaces for type safety.
- Data model interfaces
- API response interfaces
- Request payload interfaces
- Configuration interfaces

### Migrations (`/migrations`)
Database migration scripts.
- Schema change scripts
- Data migration scripts
- Rollback scripts

## Usage

Models are used throughout the application for:
- Database operations
- API validation
- Data transformation
- Type checking

## Database Integration

Supports multiple database systems:
- PostgreSQL
- MongoDB
- MySQL (configurable)

## Best Practices

- Use consistent naming conventions
- Document relationships between entities
- Include validation rules in schemas
- Version control for schema changes
