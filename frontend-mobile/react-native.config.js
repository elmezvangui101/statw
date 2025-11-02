/**
 * React Native Configuration File
 * https://github.com/react-native-community/cli/blob/main/docs/configuration.md
 */

const { withNativeBase } = require('native-base/withNativeBase');
const path = require('path');

module.exports = {
  project: {
    ios: {
      unstable_reactLegacyComponentNames: [
        'RNSScreen',
        'RNSScreenStack',
        'RNSScreenStackHeaderConfig',
        'RNSScreenStackHeaderSubview',
        'RNSScreenStackHeaderSubviewType',
        'RNSSwipeGestureRecognizer'
      ]
    },
    android: {
      unstable_reactLegacyComponentNames: [
        'RNSScreen',
        'RNSScreenStack',
        'RNSScreenStackHeaderConfig',
        'RNSScreenStackHeaderSubview',
        'RNSScreenStackHeaderSubviewType',
        'RNSSwipeGestureRecognizer'
      ]
    }
  },
  // Android specific configuration
  android: {
    name: 'frontend_mobile',
    package: 'com.frontend_mobile.app',
    // Android app configuration
    config: {
      googleMapsApiKey: '',
      appCenter: {
        android: {
          appSecret: ''
        },
        ios: {
          appSecret: ''
        }
      }
    },
    // Android build configurations
    buildTypes: {
      debug: {
        signingConfig: 'androidDebug'
      },
      release: {
        signingConfig: 'androidRelease',
        minifyEnabled: true,
        proguardFiles: [
          'proguard-rules.pro',
          'proguard-rn-common.pro',
          'proguard-rncore.pro',
          'proguard-optimize.pro',
          'proguard-rn-versioned-polyfills.pro',
          'proguard-rnpolyfills.pro',
          'proguard-modern-rtnative-proguard.pro'
        ]
      }
    },
    // Android native module configuration
    dependencies: {
      // Add native dependencies configuration if needed
    }
  },
  // iOS specific configuration
  ios: {
    name: 'frontend_mobile',
    bundleId: 'com.frontend_mobile.app',
    scheme: 'frontend_mobile',
    // iOS build configurations
    buildConfiguration: {
      Debug: {
        buildSettings: {
          ENABLE_BITCODE: 'NO',
          GCC_PREPROCESSOR_DEFINITIONS: [
            '$(inherited)',
            'DEBUG=1'
          ],
          IPHONEOS_DEPLOYMENT_TARGET: '11.0'
        }
      },
      Release: {
        buildSettings: {
          ENABLE_BITCODE: 'NO',
          IPHONEOS_DEPLOYMENT_TARGET: '11.0',
          HEADER_SEARCH_PATHS: [
            '$(inherited)',
            '$(SRCROOT)/../node_modules/react-native/React/**',
            '$(SRCROOT)/../node_modules/react-native/ReactBase/**',
            '$(SRCROOT)/../node_modules/react-native/ReactCommon/**',
            '$(SRCROOT)/../node_modules/react-native/Libraries/**',
            '$(SRCROOT)/../node_modules/react-native/ReactNativeSDK/**',
            '$(SRCROOT)/../node_modules/react-native/ReactNativeSDK/ReactCommon/**'
          ]
        }
      }
    },
    // iOS native module configuration
    dependencies: {
      // Add native dependencies configuration if needed
    },
    // iOS Info.plist configuration
    info: {
      NSLocationWhenInUseUsageDescription: 'This app needs access to location when the app is in use',
      NSLocationAlwaysAndWhenInUseUsageDescription: 'This app needs access to location when the app is in use',
      NSPhotoLibraryUsageDescription: 'This app needs access to photo library to select images',
      NSCameraUsageDescription: 'This app needs access to camera to take pictures',
      NSMicrophoneUsageDescription: 'This app needs access to microphone to record audio',
      NSContactsUsageDescription: 'This app needs access to contacts to access your contact list',
      NSFaceIDUsageDescription: 'This app needs access to Face ID for authentication'
    }
  },
  // Extra configuration for React Native
  extra: {
    // Enable Hermes for better performance
    hermes: {
      enabled: true
    },
    // Platform-specific configuration
    platforms: {
      ios: {
        project: 'ios/frontend_mobile.xcodeproj',
        workspace: 'ios/frontend_mobile.xcworkspace',
        scheme: 'frontend_mobile',
        configuration: 'Debug'
      },
      android: {
        project: 'android/app/build.gradle',
        flavorDimensions: 'default'
      }
    },
    // Native module configuration
    nativeModules: {
      // Configure native modules if needed
    },
    // Web configuration (for React Native Web)
    web: {
      project: {
        webpack: 'webpack.config.js',
        babel: '.babelrc'
      }
    },
    // Debug configuration
    debug: {
      // Enable debugging tools
      reactNative: {
        enableInspector: true,
        enableJSCProfiling: true,
        enableRemoteDebugging: true,
        enableNetworkInspector: true,
        enablePerfMonitor: true
      }
    },
    // Performance configuration
    performance: {
      // Hermes optimization
      hermes: {
        enableSourceMaps: true,
        enableSymbols: true,
        enableBytecodeOptimization: true,
        enableEventLoopProfiling: true
      },
      // Metro optimization
      metro: {
        enableHotHMR: true,
        enableSymbolication: true,
        enableMinification: true,
        enableSourcemaps: true
      }
    },
    // Security configuration
    security: {
      // Enable secure storage
      secureStorage: {
        keychain: {
          serviceName: 'frontend_mobile_secure_storage'
        }
      }
    },
    // Analytics configuration
    analytics: {
      // Configure analytics services
      crashlytics: {
        enabled: false
      },
      appCenter: {
        enabled: false
      },
      googleAnalytics: {
        enabled: false
      }
    },
    // Push notifications configuration
    pushNotifications: {
      enabled: true,
      platforms: {
        ios: {
          apsEnvironment: 'development',
          certificateName: '',
          bundleId: 'com.frontend_mobile.app'
        },
        android: {
          projectId: '',
          senderId: '',
          serverKey: ''
        }
      }
    }
  },
  // Asset configuration
  assets: [
    // Add paths to additional asset folders
    path.resolve(__dirname, 'assets/fonts'),
    path.resolve(__dirname, 'assets/images'),
    path.resolve(__dirname, 'assets/icons')
  ],
  // Source file configuration
  sourceDir: 'src',
  // Platform-specific source directories
  platforms: {
    ios: {
      sourceDir: 'src'
    },
    android: {
      sourceDir: 'src'
    },
    web: {
      sourceDir: 'web/src'
    }
  },
  // Plugin configuration
  plugins: [
    // Add plugins for additional functionality
    'react-native-gesture-handler/plugin',
    'react-native-reanimated/plugin'
  ],
  // Hooks configuration
  hooks: {
    postlink: 'echo "Linking completed"',
    postinstall: 'echo "Installation completed"'
  },
  // Native module configuration
  commands: {
    // Add custom commands if needed
  },
  // Logger configuration
  logger: {
    level: 'verbose'
  }
};

// Export the configuration
module.exports = {
  ...module.exports,
  // Additional exports if needed
};