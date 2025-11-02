const { getDefaultConfig, mergeConfig } = require('@react-native/metro-config');
const path = require('path');

/**
 * React Native Metro Configuration
 * https://github.com/facebook/react-native
 *
 * @type {import('metro-config').MetroConfig}
 */
const config = {
  resolver: {
    // Add support for additional file extensions
    assetExts: [
      ...getDefaultConfig(__dirname).resolver.assetExts,
      'bin',
      'txt',
      'yml',
      'yaml',
      'json',
      'xml'
    ],
    // Add support for source extensions
    sourceExts: [
      ...getDefaultConfig(__dirname).resolver.sourceExts,
      'tsx',
      'ts',
      'json'
    ],
    // Add node_modules resolution paths
    nodeModulesPaths: [
      path.resolve(__dirname, 'node_modules'),
      path.resolve(__dirname, '../node_modules')
    ],
    // Resolve symlinks to support packages with symlinked modules
    symlink: true,
    // Disable symlink resolution for faster builds
    platforms: [
      'native',
      'ios',
      'android',
      'web'
    ]
  },
  transformer: {
    // Use Babel to transform JavaScript and TypeScript
    babelTransformerPath: require.resolve('react-native-svg-transformer'),
    svgAssetExts: [
      'svg'
    ],
    // SVG transformer configuration
    svgAssetExts: ['svg'],
    // Minify configuration
    minifierConfig: {
      keep_fnames: true,
      mangle: {
        keep_fnames: true
      }
    }
  },
  serializer: {
    // Enable inline requires for faster startup
    createModuleIdFactory: function () {
      const cache = {};
      return function (path) {
        if (!cache[path]) {
          cache[path] = require('crypto').randomBytes(8).toString('hex');
        }
        return cache[path];
      };
    }
  },
  resolverMainFields: [
    'react-native',
    'browser',
    'module',
    'main'
  ],
  // Cache configuration
  cacheStores: [
    'metro-file-cache'
  ],
  // Enable hot reloading
  experimentalImportSupport: false,
  // Platform-specific configuration
  platforms: {
    native: 'metro-react-native-babel-transformer',
    web: require.resolve('react-native-web/dist/exports/createElement'),
    ios: 'metro-react-native-babel-transformer',
    android: 'metro-react-native-babel-transformer'
  },
  // Transform defaults
  getTransformModulePath: function () {
    return require.resolve('metro-react-native-babel-transformer');
  },
  // Watch folders
  watchFolders: [
    // Add additional watch folders if needed
  ],
  // Server configuration
  server: {
    port: 8081,
    host: 'localhost'
  },
  // Reset cache flag
  resetCache: false,
  // Root directory
  root: __dirname,
  // Maximum worker limit
  maxWorkers: Math.floor(require('os').cpus().length / 2)
};

// Merge with default config
module.exports = mergeConfig(getDefaultConfig(__dirname), config);

// Additional configuration for TypeScript
module.exports.resolver.platforms = ['ios', 'android', 'native', 'web'];