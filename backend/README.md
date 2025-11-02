# Backend - StatW API Server

This directory contains the backend API server for StatW, providing RESTful endpoints for statistical analysis and data processing.

## Structure

```
backend/
├── app/                 # Main application code
│   ├── api/            # API routes and controllers
│   ├── models/         # Data models and schemas
│   ├── services/       # Business logic services
│   ├── data_pipeline/  # Data processing and transformation
│   └── utils/          # Utility functions and helpers
└── tests/              # Backend test suite
```

## Key Components

### API (`/api`)
Contains all API route handlers and controllers. Organized by feature/domain.

### Models (`/models`)
Data models, schemas, and database entities. Includes:
- Statistical models
- Data schemas
- User models
- Analysis result models

### Services (`/services`)
Business logic layer containing:
- Statistical calculation services
- Data processing services
- Authentication services
- External API integrations

### Data Pipeline (`/data_pipeline`)
Data processing and transformation workflows:
- Data ingestion pipelines
- Statistical analysis workflows
- Data validation and cleaning
- Result aggregation

### Utils (`/utils`)
Utility functions and helpers:
- Common utilities
- Validation helpers
- Configuration management
- Logging utilities

## Running the Backend

### Development
```bash
npm run dev
```
Starts the development server with hot reload.

### Production
```bash
npm run build
npm start
```
Builds and starts the production server.

### Testing
```bash
npm test
```
Runs the test suite.

## API Documentation

API documentation is available at `/api/docs` when running in development mode.

## Environment Variables

Create a `.env` file in this directory with:

```
PORT=3001
NODE_ENV=development
DATABASE_URL=your_database_url
API_KEY=your_api_key
```

## Dependencies

Key dependencies include:
- Express.js (web framework)
- Database client (PostgreSQL/MongoDB)
- Statistical analysis libraries
- Authentication middleware
- Validation libraries
