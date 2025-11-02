# API Directory

Contains all API route handlers and controllers for the backend server.

## Structure

```
api/
├── routes/        # Route definitions
├── controllers/   # Request handlers
├── middleware/    # Custom middleware
└── validators/    # Request validation schemas
```

## Contents

### Routes (`/routes`)
Defines all API endpoints and their corresponding handlers.
- Authentication routes
- Statistical analysis routes
- Data management routes
- User management routes

### Controllers (`/controllers`)
Business logic for handling API requests.
- Request processing
- Response formatting
- Error handling
- Data validation

### Middleware (`/middleware`)
Custom Express middleware functions.
- Authentication middleware
- Logging middleware
- Rate limiting
- CORS configuration

### Validators (`/validators`)
Input validation schemas and utilities.
- Request body validation
- Query parameter validation
- File upload validation

## Usage

Routes are mounted in the main server file and controllers handle the business logic.

## API Design Principles

- RESTful API design
- Consistent response format
- Proper HTTP status codes
- Comprehensive error handling
- Input validation and sanitization
