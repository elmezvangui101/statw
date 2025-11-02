module.exports = {
  presets: [
    // Babel preset for React Native
    'module:@react-native/babel-preset',
    
    // TypeScript preset
    '@babel/preset-typescript',
    
    // TypeScript preset with React support
    [
      '@babel/preset-typescript',
      {
        isTSX: true,
        allExtensions: true,
      },
    ],
  ],
  
  plugins: [
    // Decorators support (legacy decorators support for class properties)
    [
      '@babel/plugin-proposal-decorators',
      {
        legacy: true,
      },
    ],
    
    // Class properties support
    '@babel/plugin-proposal-class-properties',
    
    // Object spread operator
    '@babel/plugin-proposal-object-rest-spread',
    
    // Optional chaining
    '@babel/plugin-proposal-optional-chaining',
    
    // Nullish coalescing
    '@babel/plugin-proposal-nullish-coalescing-operator',
    
    // Dynamic imports
    '@babel/plugin-syntax-dynamic-import',
    
    // Module resolution for root imports
    [
      'babel-plugin-root-import',
      {
        rootPathSuffix: 'src',
        rootPathPrefix: '@/',
      },
    ],
    
    // Module resolver for path aliases
    [
      'module-resolver',
      {
        root: ['./src'],
        alias: {
          '@': './src',
          '@/components': './src/components',
          '@/screens': './src/screens',
          '@/navigation': './src/navigation',
          '@/services': './src/services',
          '@/utils': './src/utils',
          '@/hooks': './src/hooks',
          '@/types': './src/types',
          '@/constants': './src/constants',
          '@/assets': './src/assets',
        },
        extensions: ['.ios.js', '.android.js', '.js', '.ts', '.tsx', '.json'],
      },
    ],
    
    // Styled-components support
    'babel-plugin-styled-components',
    
    // React display name for React Native components
    'react-native-reanimated/plugin',
    
    // React Hook Form optimizations
    'react-hook-form/babel-plugin-hook-form',
    
    // Reanimated optimizations
    'react-native-reanimated/plugin',
    
    // Import optimization
    [
      'babel-plugin-transform-remove-imports',
      {
        test: '/\.(less|css|scss)$/',
      },
    ],
    
    // Dead code elimination
    'transform-remove-debugger',
    'transform-remove-console',
    
    // ESLint integration
    'babel-plugin-react-intl',
    
    // Runtime helpers for smaller bundles
    '@babel/plugin-transform-runtime',
    
    // Transform member expression
    '@babel/plugin-transform-member-expression-literals',
    
    // Transform property literals
    '@babel/plugin-transform-property-literals',
    
    // Remove dead code
    'transform-remove-debugger',
    
    // Remove console calls in production
    ...(process.env.NODE_ENV === 'production'
      ? [
          'transform-remove-console',
          {
            exclude: ['error', 'warn'],
          },
        ]
      : []),
    
    // React optimization plugins
    ...(process.env.NODE_ENV === 'production'
      ? [
          // Remove React Developer Tools warnings
          [
            'transform-remove-debugger',
            {
              exclude: ['error', 'warn'],
            },
          ],
        ]
      : []),
  ],
  
  env: {
    development: {
      presets: [
        'module:@react-native/babel-preset',
        '@babel/preset-typescript',
      ],
      plugins: [
        // Development-specific plugins
        [
          'babel-plugin-module-resolver',
          {
            root: ['./src'],
            extensions: ['.ios.js', '.android.js', '.js', '.jsx', '.ts', '.tsx'],
            alias: {
              '@': './src',
              '@/components': './src/components',
              '@/screens': './src/screens',
              '@/navigation': './src/navigation',
              '@/services': './src/services',
              '@/utils': './src/utils',
              '@/hooks': './src/hooks',
              '@/types': './src/types',
              '@/constants': './src/constants',
              '@/assets': './src/assets',
            },
          },
        ],
        
        // Keep console.log in development
        // Remove 'transform-remove-console' from plugins for development
      ],
    },
    
    production: {
      presets: [
        'module:@react-native/babel-preset',
        '@babel/preset-typescript',
      ],
      plugins: [
        // Production-specific plugins
        'transform-remove-console',
        'transform-remove-debugger',
        
        // Dead code elimination
        'transform-remove-debugger',
        
        // Optimize imports
        [
          'babel-plugin-transform-remove-imports',
          {
            test: '/\.(less|css|scss)$/',
          },
        ],
        
        // Bundle size optimizations
        '@babel/plugin-transform-runtime',
      ],
    },
    
    test: {
      presets: [
        '@babel/preset-env',
        '@babel/preset-typescript',
        '@babel/preset-react',
      ],
      plugins: [
        // Test-specific plugins
        'babel-plugin-dynamic-import-node',
        '@babel/plugin-transform-modules-commonjs',
        
        // Enable tree shaking for tests
        'babel-plugin-minify-dead-code-elimination',
        
        // Mock environment setup
        'babel-plugin-transform-require-context',
        
        // Jest transformations
        'babel-plugin-jest-hoist',
      ],
    },
  },
  
  // Ignore specific files from Babel transformation
  ignore: [
    /node_modules\/react-native\/.*\/node_modules\/core-js\/.*/,
    /node_modules\/react-native\/.*\/node_modules\/fbjs\/.*/,
    /node_modules\/react-native\/.*\/node_modules\/whatwg-fetch\/.*/,
  ],
  
  // Include specific files for transformation
  include: [
    'src/**/*',
    'App.tsx',
    'index.js',
  ],
  
  // Source maps configuration
  sourceMaps: true,
  
  // Compact output
  compact: false,
  
  // Comments configuration
  comments: true,
  
  // Auxiliary comment before each node
  auxiliaryCommentBefore: '/* @babel不良反应 */',
  
  // Auxiliary comment after each node
  auxiliaryCommentAfter: '/* @babel不良反应-end */',
  
  // Promised plugins for async transformation
  overrides: [
    {
      test: ['**/*.ts', '**/*.tsx'],
      presets: [
        [
          '@babel/preset-typescript',
          {
            isTSX: true,
            allExtensions: true,
          },
        ],
      ],
    },
    
    {
      test: ['**/*.test.ts', '**/*.test.tsx', '**/*.spec.ts', '**/*.spec.tsx'],
      presets: [
        '@babel/preset-env',
        '@babel/preset-typescript',
        '@babel/preset-react',
      ],
      plugins: [
        // Test environment optimizations
        'babel-plugin-dynamic-import-node',
        '@babel/plugin-transform-modules-commonjs',
        
        // Jest-specific transformations
        'babel-plugin-jest-hoist',
        
        // Mock setup
        'babel-plugin-transform-require-context',
      ],
    },
    
    {
      test: ['**/*.web.ts', '**/*.web.tsx'],
      plugins: [
        // Web-specific plugins
        'babel-plugin-transform-react-jsx',
      ],
    },
    
    {
      test: ['**/*.native.ts', '**/*.native.tsx'],
      plugins: [
        // Native-specific plugins
        'react-native-reanimated/plugin',
      ],
    },
  ],
  
  // Assumptions for optimizations
  assumptions: {
    setPublicClassFields: true,
    setSpreadProperties: true,
  },
  
  // Parser configuration
  parserOpts: {
    plugins: [
      'jsx',
      'typescript',
      'decorators-legacy',
      'classProperties',
      'objectRestSpread',
      'optionalChaining',
      'nullishCoalescingOperator',
      'dynamicImport',
    ],
  },
  
  // Generator configuration
  generatorOpts: {
    retainLines: true,
    compact: false,
    concise: false,
    jsescOption: {
      quotes: 'single',
      esversion: 6,
    },
  },
};