module.exports = {
  // Test environment
  testEnvironment: 'node',
  
  // Test file patterns
  testMatch: [
    '**/__tests__/**/*.[jt]s?(x)',
    '**/?(*.)+(spec|test).[jt]s?(x)',
    '**/__tests__/**/*.[jt]s?(x)',
    '**/?(*.)+(spec|test).[jt]s?(x)'
  ],
  
  // Files to ignore
  testPathIgnorePatterns: [
    '/node_modules/',
    '/android/',
    '/ios/',
    '/__tests__/jest-setup.js',
    '/__tests__/jest-teardown.js'
  ],
  
  // Files to transform
  transformIgnorePatterns: [
    'node_modules/(?!(react-native|@react-native|@react-navigation|react-native-vector-icons|react-native-linear-gradient|react-native-svg|react-native-reanimated|react-native-gesture-handler)/)'
  ],
  
  // Module file extensions
  moduleFileExtensions: [
    'ts',
    'tsx',
    'js',
    'jsx',
    'json',
    'node'
  ],
  
  // Module name mapping
  moduleNameMapping: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@/components/(.*)$': '<rootDir>/src/components/$1',
    '^@/screens/(.*)$': '<rootDir>/src/screens/$1',
    '^@/navigation/(.*)$': '<rootDir>/src/navigation/$1',
    '^@/services/(.*)$': '<rootDir>/src/services/$1',
    '^@/utils/(.*)$': '<rootDir>/src/utils/$1',
    '^@/hooks/(.*)$': '<rootDir>/src/hooks/$1',
    '^@/types/(.*)$': '<rootDir>/src/types/$1',
    '^@/constants/(.*)$': '<rootDir>/src/constants/$1',
    '^@/assets/(.*)$': '<rootDir>/src/assets/$1'
  },
  
  // Setup files
  setupFilesAfterEnv: [
    '<rootDir>/jest.setup.js'
  ],
  
  // Test runner
  runner: 'jest-runner',
  
  // Coverage configuration
  collectCoverageFrom: [
    'src/**/*.{ts,tsx}',
    '!src/**/*.d.ts',
    '!src/index.ts',
    '!src/**/*.stories.{ts,tsx}',
    '!src/**/*.test.{ts,tsx}',
    '!src/**/*.spec.{ts,tsx}'
  ],
  
  // Coverage directories
  coverageDirectory: 'coverage',
  
  // Coverage reporters
  coverageReporters: [
    'text',
    'text-summary',
    'html',
    'lcov',
    'clover'
  ],
  
  // Coverage thresholds
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 80,
      statements: 80
    },
    './src/components/': {
      branches: 90,
      functions: 90,
      lines: 90,
      statements: 90
    }
  },
  
  // Coverage path ignore patterns
  coveragePathIgnorePatterns: [
    '/node_modules/',
    '/android/',
    '/ios/',
    '/__tests__/',
    '/jest.setup.js',
    '/jest.teardown.js'
  ],
  
  // Snapshot serializers
  snapshotSerializers: [
    'enzyme-to-json/serializer'
  ],
  
  // Test timeout
  testTimeout: 30000,
  
  // Verbose output
  verbose: true,
  
  // Clear mocks between tests
  clearMocks: true,
  
  // Restore mocks after each test
  restoreMocks: true,
  
  // Reset mocks after each test
  resetMocks: true,
  
  // Global test environment variables
  globals: {
    'ts-jest': {
      useESM: true,
      tsconfig: {
        jsx: 'react'
      }
    }
  },
  
  // Maximum worker threads
  maxWorkers: '50%',
  
  // Test results processor
  testResultsProcessor: undefined,
  
  // Test runner
  testRunner: 'jest-circus',
  
  // Test environment options
  testEnvironmentOptions: {},
  
  // Test location in results
  testLocationInResults: false,
  
  // reporters
  reporters: [
    'default',
    [
      'jest-junit',
      {
        outputDirectory: 'test-results',
        outputName: 'junit.xml',
        suiteName: 'jest tests',
        suiteNameTemplate: '{filepath}',
        classNameTemplate: '{classname}',
        titleTemplate: '{title}'
      }
    ]
  ],
  
  // Projects
  projects: undefined,
  
  // Run tests by path patterns
  testPathPatterns: [],
  
  // Run tests by test names patterns
  testNamePattern: '',
  
  // Unittest pattern
  testRegex: '',
  
  // Transform
  transform: {
    '^.+\\.(js|jsx|ts|tsx)$': [
      'babel-jest',
      {
        presets: [
          '@react-native/babel-preset',
          '@babel/preset-typescript'
        ],
        plugins: [
          'babel-plugin-styled-components',
          'babel-plugin-module-resolver',
          [
            'babel-plugin-root-import',
            {
              rootPathSuffix: 'src'
            }
          ]
        ]
      }
    ]
  },
  
  // ModuleDirectories
  moduleDirectories: [
    'node_modules',
    'src'
  ],
  
  // Roots
  roots: [
    '<rootDir>',
    '<rootDir>/src'
  ],
  
  // Test runner options
  testRunner: 'jest-circus/runner',
  
  // Detect open handles
  detectOpenHandles: true,
  
  // Force exit
  forceExit: true,
  
  // Detect leaks
  detectLeaks: false,
  
  // ErrorOnDeprecated
  errorOnDeprecated: false,
  
  // Extra globals
  globals: {
    'ts-jest': {
      tsconfig: {
        jsx: 'react-native'
      }
    }
  },
  
  // Test environment jsdom
  testEnvironment: 'jsdom',
  
  // Setup files after env
  setupFilesAfterEnv: [
    '<rootDir>/jest.setup.js',
    '<rootDir>/jest.setup-after-env.js'
  ],
  
  // Test environment options
  testEnvironmentOptions: {
    url: 'http://localhost'
  },
  
  // Global setup
  globalSetup: undefined,
  
  // Global teardown
  globalTeardown: undefined,
  
  // TestTimeout
  testTimeout: 10000,
  
  // Watch plugins
  watchPlugins: [
    'jest-watch-typeahead/filename',
    'jest-watch-typeahead/testname'
  ],
  
  // Watchman
  watchman: true,
  
  // Watch path ignore patterns
  watchPathIgnorePatterns: [
    '/node_modules/',
    '/coverage/',
    '/dist/',
    '/build/',
    '/.git/'
  ],
  
  // Notification
  notify: false,
  
  // Notify mode
  notifyMode: 'failure-change',
  
  // Reset modules
  resetModules: false,
  
  // Resolver
  resolver: undefined,
  
  // Resource path ignore patterns
  resourcePathIgnorePatterns: [
    '/node_modules/',
    '/coverage/',
    '/dist/',
    '/build/'
  ],
  
  // Roots
  roots: [
    '<rootDir>/src'
  ],
  
  // Runner
  runner: 'jest-runner',
  
  // Setup files
  setupFiles: [],
  
  // Setup files after env
  setupFilesAfterEnv: [
    '<rootDir>/jest.setup.js'
  ],
  
  // Silent
  silent: false,
  
  // Snapshot format
  snapshotFormat: {
    escapeString: true,
    printBasicPrototype: false
  },
  
  // Test location in results
  testLocationInResults: true,
  
  // Test runner
  testRunner: 'jest-circus/runner',
  
  // Update snapshot
  updateSnapshot: false,
  
  // Use Stderr
  useStderr: false,
  
  // Watchman
  watchman: true
};