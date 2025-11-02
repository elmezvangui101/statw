/**
 * Jest Setup File
 * This file is executed before each test file runs and sets up the testing environment.
 */

// Mock React Native
jest.mock('react-native/Libraries/Utilities/Platform', () => ({
  OS: 'ios',
  select: (obj) => obj.ios || obj.default,
}));

// Mock React Native modules
jest.mock('react-native', () => {
  const RN = jest.requireActual('react-native');
  // Mock additional modules if needed
  return RN;
});

// Mock react-native-gesture-handler
jest.mock('react-native-gesture-handler', () => {
  return {
    PanGestureHandler: () => null,
    ScrollView: () => null,
    Directions: { DIRECTION_LEFT: 1, DIRECTION_RIGHT: 2 },
  };
});

// Mock react-native-reanimated
jest.mock('react-native-reanimated', () => {
  return {
    default: jest.fn(),
    Value: jest.fn(),
    event: jest.fn(),
    add: jest.fn(),
    sub: jest.fn(),
    multiply: jest.fn(),
    divide: jest.fn(),
    modulo: jest.fn(),
    sqrt: jest.fn(),
    exp: jest.fn(),
    round: jest.fn(),
    floor: jest.fn(),
    ceil: jest.fn(),
    max: jest.fn(),
    min: jest.fn(),
    event: jest.fn(),
    spring: jest.fn(),
    timing: jest.fn(),
    block: jest.fn(),
    set: jest.fn(),
    cond: jest.fn(),
    eq: jest.fn(),
    neq: jest.fn(),
    lessThan: jest.fn(),
    lessThanOrEqual: jest.fn(),
    greaterThan: jest.fn(),
    greaterThanOrEqual: jest.fn(),
    and: jest.fn(),
    or: jest.fn(),
    not: jest.fn(),
    easing: jest.fn(),
  };
});

// Mock react-native-svg
jest.mock('react-native-svg', () => {
  return {
    Svg: () => null,
    Circle: () => null,
    Path: () => null,
    Rect: () => null,
    Text: () => null,
    Defs: () => null,
    LinearGradient: () => null,
    Stop: () => null,
    RadialGradient: () => null,
    G: () => null,
    ClipPath: () => null,
    Polygon: () => null,
    Polyline: () => null,
    Line: () => null,
    Ellipse: () => null,
    Mask: () => null,
    Pattern: () => null,
    Marker: () => null,
    Filter: () => null,
    feGaussianBlur: () => null,
    feOffset: () => null,
    feBlend: () => null,
    feColorMatrix: () => null,
    feComposite: () => null,
    feFlood: () => null,
    feFuncA: () => null,
    feFuncB: () => null,
    feFuncG: () => null,
    feFuncR: () => null,
    feMerge: () => null,
    feMergeNode: () => null,
    feMorphology: () => null,
    feTile: () => null,
    feTurbulence: () => null,
    feComponentTransfer: () => null,
    feDisplacementMap: () => null,
    feGaussianBlur: () => null,
    feColorMatrix: () => null,
  };
});

// Mock AsyncStorage
jest.mock('@react-native-async-storage/async-storage', () =>
  require('@react-native-async-storage/async-storage')
);

// Mock react-native-keychain
jest.mock('react-native-keychain', () => ({
  setInternetCredentials: jest.fn(),
  getInternetCredentials: jest.fn(),
  resetInternetCredentials: jest.fn(),
  setGenericPassword: jest.fn(),
  getGenericPassword: jest.fn(),
  resetGenericPassword: jest.fn(),
}));

// Mock react-native-permissions
jest.mock('react-native-permissions', () => ({
  PERMISSIONS: {},
  RESULTS: {},
  check: jest.fn(),
  request: jest.fn(),
  requestMultiple: jest.fn(),
}));

// Mock react-native-image-picker
jest.mock('react-native-image-picker', () => ({
  showImagePicker: jest.fn(),
  launchCamera: jest.fn(),
  launchImageLibrary: jest.fn(),
}));

// Mock Victory Native
jest.mock('victory-native', () => ({
  VictoryChart: () => null,
  VictoryLine: () => null,
  VictoryBar: () => null,
  VictoryPie: () => null,
  VictoryAxis: () => null,
  VictoryTheme: {},
}));

// Mock react-native-linear-gradient
jest.mock('react-native-linear-gradient', () => 'LinearGradient');

// Mock react-native-vector-icons
jest.mock('react-native-vector-icons', () => {
  return {
    Ionicons: () => null,
    MaterialIcons: () => null,
    FontAwesome: () => null,
    Entypo: () => null,
    EvilIcons: () => null,
    Feather: () => null,
    Foundation: () => null,
    AntDesign: () => null,
    Octicons: () => null,
    SimpleLineIcons: () => null,
    Zocial: () => null,
    Fontisto: () => null,
  };
});

// Mock react-native-safe-area-context
jest.mock('react-native-safe-area-context', () => {
  return {
    SafeAreaProvider: ({ children }) => children,
    SafeAreaView: ({ children }) => children,
    useSafeArea: () => ({ top: 0, bottom: 0, left: 0, right: 0 }),
  };
});

// Mock react-native-screens
jest.mock('react-native-screens', () => {
  return {
    enableScreens: jest.fn(),
    screensEnabled: jest.fn(),
    Screen: () => null,
    ScreenContainer: () => null,
    ScreenStack: () => null,
    ScreenStackHeaderConfig: () => null,
    ScreenStackHeaderSubview: () => null,
  };
});

// Mock react-native-status-bar-height
jest.mock('react-native-status-bar-height', () => ({
  getStatusBarHeight: jest.fn(() => 20),
}));

// Mock react-native-skeleton-placeholder
jest.mock('react-native-skeleton-placeholder', () => ({
  SkeletonPlaceholder: () => null,
  SkeletonPlaceholderItem: () => null,
}));

// Mock axios
jest.mock('axios', () => ({
  get: jest.fn(() => Promise.resolve({ data: {} })),
  post: jest.fn(() => Promise.resolve({ data: {} })),
  put: jest.fn(() => Promise.resolve({ data: {} })),
  delete: jest.fn(() => Promise.resolve({ data: {} })),
  interceptors: {
    request: { use: jest.fn(), eject: jest.fn() },
    response: { use: jest.fn(), eject: jest.fn() },
  },
}));

// Global mocks for React Navigation
jest.mock('@react-navigation/native', () => {
  const actualNav = jest.requireActual('@react-navigation/native');
  return {
    ...actualNav,
    useNavigation: () => ({
      navigate: jest.fn(),
      goBack: jest.fn(),
      dispatch: jest.fn(),
      setParams: jest.fn(),
      state: { routeName: 'Home', params: {} },
      getParam: jest.fn(),
      canGoBack: jest.fn(() => true),
    }),
    useNavigationState: () => 0,
    useRoute: () => ({
      params: {},
      name: 'TestRoute',
    }),
  };
});

// Mock react-hook-form
jest.mock('react-hook-form', () => ({
  useForm: () => ({
    register: jest.fn(),
    handleSubmit: jest.fn(),
    control: {},
    formState: { errors: {} },
    watch: jest.fn(),
    setValue: jest.fn(),
    getValues: jest.fn(),
    reset: jest.fn(),
    resetField: jest.fn(),
    setError: jest.fn(),
    clearErrors: jest.fn(),
    trigger: jest.fn(),
    getFieldState: jest.fn(),
  }),
  Controller: () => null,
  useController: () => ({
    field: {},
    fieldState: {},
    formState: {},
  }),
  useFormContext: () => ({}),
}));

// Mock Zustand
jest.mock('zustand', () => {
  const actualZustand = jest.requireActual('zustand');
  return {
    ...actualZustand,
    create: actualZustand.create,
    subscribeWithSelector: jest.fn(() => (fn) => fn),
    persist: jest.fn(() => (fn) => fn),
    immer: jest.fn(() => (fn) => fn),
  };
});

// Global test environment setup
global.fetch = jest.fn(() =>
  Promise.resolve({
    json: () => Promise.resolve({}),
    text: () => Promise.resolve(''),
    status: 200,
    ok: true,
  })
);

// Mock console methods in test environment
global.console = {
  ...console,
  // Uncomment to ignore console.warn and console.error during tests
  // warn: jest.fn(),
  // error: jest.fn(),
};

// Mock timers
jest.useFakeTimers();

// Suppress React Native warnings in tests
const originalWarn = console.warn;
console.warn = (...args) => {
  if (
    typeof args[0] === 'string' &&
    args[0].includes('Warning: React Native.createFactory')
  ) {
    return;
  }
  originalWarn.call(console, ...args);
};

// Mock Date.now for consistent test results
const mockDate = new Date('2023-01-01T00:00:00Z');
global.Date.now = jest.fn(() => mockDate.getTime());

// Mock URL.createObjectURL
global.URL.createObjectURL = jest.fn(() => 'mock-url');

// Mock URL.revokeObjectURL
global.URL.revokeObjectURL = jest.fn();

// Mock matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: jest.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: jest.fn(), // Deprecated
    removeListener: jest.fn(), // Deprecated
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
    dispatchEvent: jest.fn(),
  })),
});

// Mock window dimensions
global.window = {
  ...global.window,
  width: 375,
  height: 812,
};

// Mock performance.now
global.performance = {
  ...global.performance,
  now: jest.fn(() => Date.now()),
};

// Mock requestAnimationFrame
global.requestAnimationFrame = jest.fn((cb) => setTimeout(cb, 0));
global.cancelAnimationFrame = jest.fn();

// Mock crypto
global.crypto = {
  ...global.crypto,
  getRandomValues: jest.fn(),
};

// Mock ResizeObserver
global.ResizeObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// Mock IntersectionObserver
global.IntersectionObserver = jest.fn().mockImplementation(() => ({
  observe: jest.fn(),
  unobserve: jest.fn(),
  disconnect: jest.fn(),
}));

// Clear all mocks before each test
beforeEach(() => {
  jest.clearAllMocks();
});

// Custom matchers
expect.extend({
  toHaveBeenCalledWithMatch(received, ...expectedArgs) {
    const pass = received.mock.calls.some((call) => {
      return expectedArgs.every((expectedArg, index) => {
        if (typeof expectedArg === 'object' && expectedArg !== null) {
          return JSON.stringify(expectedArg) === JSON.stringify(call[index]);
        }
        return call[index] === expectedArg;
      });
    });
    
    if (pass) {
      return {
        message: () => `expected ${received.getMockName()} not to have been called with ${expectedArgs.join(', ')}`,
        pass: true,
      };
    } else {
      return {
        message: () => `expected ${received.getMockName()} to have been called with ${expectedArgs.join(', ')} but was called with ${received.mock.calls.map((call) => `(${call.join(', ')})`).join(', ')}`,
        pass: false,
      };
    }
  },
  
  toBeValidDate(received) {
    const isValid = received instanceof Date && !isNaN(received);
    return {
      message: () => `expected ${received} to be a valid date`,
      pass: isValid,
    };
  },
  
  toBeValidColor(received) {
    const isValid = /^#([0-9A-F]{3}){1,2}$/i.test(received) || 
                   /^rgb\(\s*([01]?\d|2[0-3]),\s*([01]?\d|2[0-3]),\s*([01]?\d|2[0-3])\s*\)$/i.test(received) ||
                   /^rgba\(\s*([01]?\d|2[0-3]),\s*([01]?\d|2[0-3]),\s*([01]?\d|2[0-3]),\s*(0|1|0?\.\d+)\s*\)$/i.test(received);
    return {
      message: () => `expected ${received} to be a valid color`,
      pass: isValid,
    };
  },
});

// Additional setup for React Testing Library
import '@testing-library/jest-dom';

// Export cleanup function for manual cleanup if needed
export const cleanup = () => {
  jest.clearAllTimers();
};