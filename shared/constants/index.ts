// =============================================================================
// WNBA TEAM CONSTANTS
// =============================================================================

export const WNBA_TEAMS = {
  ATLANTA_DREAM: {
    name: 'Atlanta Dream',
    abbreviation: 'ATL',
    city: 'Atlanta',
    colors: {
      primary: '#FF0000',
      secondary: '#000000',
      accent: '#FFFFFF'
    }
  },
  CHICAGO_SKY: {
    name: 'Chicago Sky',
    abbreviation: 'CHI',
    city: 'Chicago',
    colors: {
      primary: '#8C5B2E',
      secondary: '#000000',
      accent: '#FFA500'
    }
  },
  CONNECTICUT_SUN: {
    name: 'Connecticut Sun',
    abbreviation: 'CON',
    city: 'Connecticut',
    colors: {
      primary: '#A00000',
      secondary: '#FFFFFF',
      accent: '#FFD700'
    }
  },
  DALLAS_WINGS: {
    name: 'Dallas Wings',
    abbreviation: 'DAL',
    city: 'Dallas',
    colors: {
      primary: '#FF0000',
      secondary: '#000000',
      accent: '#FFFFFF'
    }
  },
  INDIANA_FEVER: {
    name: 'Indiana Fever',
    abbreviation: 'IND',
    city: 'Indianapolis',
    colors: {
      primary: '#00417E',
      secondary: '#FDB526',
      accent: '#FFFFFF'
    }
  },
  LAS_VEGAS_ACES: {
    name: 'Las Vegas Aces',
    abbreviation: 'LV',
    city: 'Las Vegas',
    colors: {
      primary: '#C8102E',
      secondary: '#000000',
      accent: '#FFFFFF'
    }
  },
  LOS_ANGELES_SPARKS: {
    name: 'Los Angeles Sparks',
    abbreviation: 'LVA',
    city: 'Los Angeles',
    colors: {
      primary: '#502D83',
      secondary: '#FFFFFF',
      accent: '#FDB913'
    }
  },
  MINNESOTA_LYNX: {
    name: 'Minnesota Lynx',
    abbreviation: 'MIN',
    city: 'Minneapolis',
    colors: {
      primary: '#0F5B82',
      secondary: '#93D6F0',
      accent: '#FFFFFF'
    }
  },
  NEW_YORK_LIBERTY: {
    name: 'New York Liberty',
    abbreviation: 'NYL',
    city: 'New York',
    colors: {
      primary: '#000000',
      secondary: '#00B5E2',
      accent: '#FFFFFF'
    }
  },
  PHOENIX_MERCURY: {
    name: 'Phoenix Mercury',
    abbreviation: 'PHX',
    city: 'Phoenix',
    colors: {
      primary: '#1C1160',
      secondary: '#FFDB58',
      accent: '#FFFFFF'
    }
  },
  SEATTLE_STORM: {
    name: 'Seattle Storm',
    abbreviation: 'SEA',
    city: 'Seattle',
    colors: {
      primary: '#2E8B57',
      secondary: '#FFFFFF',
      accent: '#FFD700'
    }
  },
  WASHINGTON_MYSTICS: {
    name: 'Washington Mystics',
    abbreviation: 'WAS',
    city: 'Washington',
    colors: {
      primary: '#002B5C',
      secondary: '#E31837',
      accent: '#FFFFFF'
    }
  }
} as const;

export const TEAM_ABBREVIATIONS = Object.fromEntries(
  Object.entries(WNBA_TEAMS).map(([key, team]) => [team.abbreviation, key])
) as Record<string, keyof typeof WNBA_TEAMS>;

export const ALL_TEAM_IDS = Object.keys(WNBA_TEAMS) as (keyof typeof WNBA_TEAMS)[];

// =============================================================================
// CONFERENCE AND DIVISION CONSTANTS
// =============================================================================

export const CONFERENCES = {
  EASTERN: 'Eastern',
  WESTERN: 'Western'
} as const;

export const DIVISIONS = {
  ATLANTIC: 'Atlantic',
  CENTRAL: 'Central',
  SOUTHEAST: 'Southeast',
  NORTHWEST: 'Northwest',
  PACIFIC: 'Pacific',
  SOUTHWEST: 'Southwest'
} as const;

// Team divisions for WNBA
export const TEAM_DIVISIONS = {
  ATLANTA_DREAM: 'Southeast',
  CHICAGO_SKY: 'Central',
  CONNECTICUT_SUN: 'Atlantic',
  DALLAS_WINGS: 'Southwest',
  INDIANA_FEVER: 'Central',
  LAS_VEGAS_ACES: 'West',
  LOS_ANGELES_SPARKS: 'West',
  MINNESOTA_LYNX: 'West',
  NEW_YORK_LIBERTY: 'Atlantic',
  PHOENIX_MERCURY: 'West',
  SEATTLE_STORM: 'West',
  WASHINGTON_MYSTICS: 'Southeast'
} as const;

export const TEAM_CONFERENCES = {
  ATLANTA_DREAM: 'Eastern',
  CHICAGO_SKY: 'Eastern',
  CONNECTICUT_SUN: 'Eastern',
  DALLAS_WINGS: 'Western',
  INDIANA_FEVER: 'Eastern',
  LAS_VEGAS_ACES: 'Western',
  LOS_ANGELES_SPARKS: 'Western',
  MINNESOTA_LYNX: 'Western',
  NEW_YORK_LIBERTY: 'Eastern',
  PHOENIX_MERCURY: 'Western',
  SEATTLE_STORM: 'Western',
  WASHINGTON_MYSTICS: 'Eastern'
} as const;

// =============================================================================
// POSITION CONSTANTS
// =============================================================================

export const POSITIONS = {
  PG: 'PG',
  SG: 'SG',
  SF: 'SF',
  PF: 'PF',
  C: 'C',
  G: 'G',
  F: 'F',
  FC: 'F/C',
  GF: 'G/F'
} as const;

export const POSITION_FULL_NAMES = {
  PG: 'Point Guard',
  SG: 'Shooting Guard',
  SF: 'Small Forward',
  PF: 'Power Forward',
  C: 'Center',
  G: 'Guard',
  F: 'Forward',
  FC: 'Forward/Center',
  GF: 'Guard/Forward'
} as const;

export const GUARD_POSITIONS = ['PG', 'SG', 'G'] as const;
export const FORWARD_POSITIONS = ['SF', 'PF', 'F'] as const;
export const CENTER_POSITIONS = ['C', 'FC'] as const;
export const ALL_POSITIONS = Object.keys(POSITIONS) as Array<keyof typeof POSITIONS>;

// =============================================================================
// STATISTICS CATEGORIES
// =============================================================================

export const BASIC_STAT_CATEGORIES = {
  POINTS: 'points',
  REBOUNDS: 'rebounds',
  ASSISTS: 'assists',
  STEALS: 'steals',
  BLOCKS: 'blocks',
  TURNOVERS: 'turnovers',
  PERSONAL_FOULS: 'personalFouls',
  MINUTES: 'minutes',
  FIELD_GOALS: 'fieldGoals',
  FIELD_GOAL_ATTEMPTS: 'fieldGoalAttempts',
  FIELD_GOAL_PERCENTAGE: 'fieldGoalPercentage',
  THREE_POINTERS: 'threePointers',
  THREE_POINT_ATTEMPTS: 'threePointAttempts',
  THREE_POINT_PERCENTAGE: 'threePointPercentage',
  FREE_THROWS: 'freeThrows',
  FREE_THROW_ATTEMPTS: 'freeThrowAttempts',
  FREE_THROW_PERCENTAGE: 'freeThrowPercentage',
  OFFENSIVE_REBOUNDS: 'offensiveRebounds',
  DEFENSIVE_REBOUNDS: 'defensiveRebounds',
  PLUS_MINUS: 'plusMinus',
  GAMES: 'games',
  GAMES_STARTED: 'gamesStarted'
} as const;

export const ADVANCED_STAT_CATEGORIES = {
  TRUE_SHOOTING_PERCENTAGE: 'trueShootingPercentage',
  EFFECTIVE_FIELD_GOAL_PERCENTAGE: 'effectiveFieldGoalPercentage',
  TURNOVER_PERCENTAGE: 'turnoverPercentage',
  USAGE_RATE: 'usageRate',
  PLAYER_IMPACT_ESTIMATE: 'playerImpactEstimate',
  WIN_SHARES: 'winShares',
  BOX_PLUS_MINUS: 'boxPlusMinus',
  VALUE_OVER_REPLACEMENT_PLAYER: 'valueOverReplacementPlayer',
  OFFENSIVE_RATING: 'offensiveRating',
  DEFENSIVE_RATING: 'defensiveRating',
  PACE: 'pace',
  ESTIMATED_POSSESSIONS: 'estimatedPossessions'
} as const;

export const SHOOTING_DISTANCE_RANGES = [
  '0-3ft',
  '3-10ft', 
  '10-16ft',
  '16ft-3pt',
  '3pt'
] as const;

export const ALL_STAT_CATEGORIES = {
  ...BASIC_STAT_CATEGORIES,
  ...ADVANCED_STAT_CATEGORIES
} as const;

// =============================================================================
// SEASON CONSTANTS
// =============================================================================

export const CURRENT_SEASON = '2024-25';
export const PREVIOUS_SEASON = '2023-24';
export const SEASON_START_YEAR = 1997; // WNBA inception

export const HISTORICAL_SEASONS = [
  '2024-25',
  '2023-24',
  '2022-23',
  '2021-22',
  '2020-21',
  '2019-20',
  '2018-19',
  '2017-18',
  '2016-17',
  '2015-16',
  '2014-15',
  '2013-14',
  '2012-13',
  '2011-12',
  '2010-11',
  '2009-10',
  '2008-09',
  '2007-08',
  '2006-07',
  '2005-06',
  '2004-05',
  '2003-04',
  '2002-03',
  '2001-02',
  '2000-01',
  '1999-00',
  '1998-99',
  '1997-98'
] as const;

export const SEASON_TYPES = {
  REGULAR: 'regular',
  PLAYOFFS: 'playoffs',
  PRESEASON: 'preseason',
  ALL_STAR: 'all_star'
} as const;

export const SEASON_PHASES = {
  PRESEASON: 'preseason',
  REGULAR_SEASON: 'regular_season',
  PLAYOFFS: 'playoffs',
  OFFSEASON: 'offseason'
} as const;

// =============================================================================
// GAME CONSTANTS
// =============================================================================

export const GAME_STATUS = {
  SCHEDULED: 'scheduled',
  PRE_GAME: 'pre_game',
  LIVE: 'live',
  HALFTIME: 'halftime',
  GAME_OVER: 'game_over',
  POSTPONED: 'postponed',
  CANCELLED: 'cancelled'
} as const;

export const QUARTERS = {
  FIRST: 1,
  SECOND: 2,
  THIRD: 3,
  FOURTH: 4,
  OVERTIME_1: 5,
  OVERTIME_2: 6,
  OVERTIME_3: 7,
  OVERTIME_4: 8
} as const;

export const GAME_TYPES = {
  REGULAR_SEASON: 'regular_season',
  PLAYOFFS: 'playoffs',
  PRESEASON: 'preseason',
  ALL_STAR: 'all_star'
} as const;

export const PLAY_BY_PLAY_EVENTS = {
  BASKET: 'basket',
  FREE_THROW: 'free_throw',
  THREE_POINTER: 'three_pointer',
  BLOCK: 'block',
  STEAL: 'steal',
  TURNOVER: 'turnover',
  FOUL: 'foul',
  SUBSTITUTION: 'substitution',
  TIMEOUT: 'timeout',
  JUMP_BALL: 'jump_ball'
} as const;

export const GAME_CLOCK = {
  QUARTER_LENGTH: 600, // 10 minutes in seconds
  OVERTIME_LENGTH: 300, // 5 minutes in seconds
  PRE_GAME_TIME: 1800, // 30 minutes in seconds
  HALFTIME_LENGTH: 900 // 15 minutes in seconds
} as const;

// =============================================================================
// API ENDPOINTS
// =============================================================================

export const API_ENDPOINTS = {
  // Authentication
  LOGIN: '/auth/login',
  LOGOUT: '/auth/logout',
  REGISTER: '/auth/register',
  REFRESH_TOKEN: '/auth/refresh',
  FORGOT_PASSWORD: '/auth/forgot-password',
  RESET_PASSWORD: '/auth/reset-password',
  VERIFY_EMAIL: '/auth/verify-email',

  // Users
  USERS: '/users',
  USER_PROFILE: '/users/profile',
  USER_PREFERENCES: '/users/preferences',

  // Players
  PLAYERS: '/players',
  PLAYER_STATS: '/players/{id}/stats',
  PLAYER_COMPARISON: '/players/compare',
  PLAYER_SEARCH: '/players/search',

  // Teams
  TEAMS: '/teams',
  TEAM_ROSTER: '/teams/{id}/roster',
  TEAM_SCHEDULE: '/teams/{id}/schedule',
  TEAM_STATS: '/teams/{id}/stats',

  // Games
  GAMES: '/games',
  GAME_DETAILS: '/games/{id}',
  GAME_BOX_SCORE: '/games/{id}/box-score',
  GAME_PLAY_BY_PLAY: '/games/{id}/play-by-play',
  SCHEDULE: '/schedule',

  // Statistics
  LEAGUE_LEADERS: '/stats/leaders',
  TEAM_STATS: '/stats/teams',
  PLAYER_STATS: '/stats/players',
  ADVANCED_STATS: '/stats/advanced',

  // News
  NEWS: '/news',
  PLAYER_NEWS: '/news/players',
  TEAM_NEWS: '/news/teams',

  // Analytics
  ANALYTICS: '/analytics',
  USER_ACTIVITY: '/analytics/user-activity'
} as const;

export const API_VERSION = 'v1';
export const API_BASE_URL = process.env.REACT_APP_API_URL || 'https://api.statw.com/v1';

// =============================================================================
// ERROR MESSAGES
// =============================================================================

export const ERROR_MESSAGES = {
  // Authentication
  INVALID_CREDENTIALS: 'Invalid email or password',
  EMAIL_REQUIRED: 'Email is required',
  PASSWORD_REQUIRED: 'Password is required',
  PASSWORD_TOO_SHORT: 'Password must be at least 8 characters long',
  PASSWORD_MISMATCH: 'Passwords do not match',
  EMAIL_ALREADY_EXISTS: 'An account with this email already exists',
  EMAIL_NOT_FOUND: 'No account found with this email address',
  TOKEN_EXPIRED: 'Your session has expired. Please log in again.',
  TOKEN_INVALID: 'Invalid authentication token',
  
  // Validation
  REQUIRED_FIELD: 'This field is required',
  INVALID_EMAIL: 'Please enter a valid email address',
  INVALID_PHONE: 'Please enter a valid phone number',
  INVALID_DATE: 'Please enter a valid date',
  INVALID_NUMBER: 'Please enter a valid number',
  VALUE_TOO_LOW: 'Value is too low',
  VALUE_TOO_HIGH: 'Value is too high',
  
  // API
  NETWORK_ERROR: 'Network error. Please check your connection.',
  SERVER_ERROR: 'Server error. Please try again later.',
  NOT_FOUND: 'Resource not found',
  UNAUTHORIZED: 'You are not authorized to perform this action',
  FORBIDDEN: 'Access denied',
  RATE_LIMIT_EXCEEDED: 'Too many requests. Please try again later.',
  
  // Data
  NO_DATA_AVAILABLE: 'No data available',
  DATA_LOADING_ERROR: 'Failed to load data',
  DATA_SAVING_ERROR: 'Failed to save data',
  DELETE_CONFIRMATION: 'Are you sure you want to delete this item?',
  
  // Generic
  SOMETHING_WENT_WRONG: 'Something went wrong. Please try again.',
  OPERATION_FAILED: 'Operation failed',
  SUCCESS: 'Operation completed successfully'
} as const;

// =============================================================================
// VALIDATION RULES
// =============================================================================

export const VALIDATION_RULES = {
  // Password rules
  PASSWORD_MIN_LENGTH: 8,
  PASSWORD_REQUIRE_UPPERCASE: true,
  PASSWORD_REQUIRE_LOWERCASE: true,
  PASSWORD_REQUIRE_NUMBERS: true,
  PASSWORD_REQUIRE_SPECIAL_CHARS: true,
  
  // Name rules
  FIRST_NAME_MIN_LENGTH: 2,
  FIRST_NAME_MAX_LENGTH: 50,
  LAST_NAME_MIN_LENGTH: 2,
  LAST_NAME_MAX_LENGTH: 50,
  USERNAME_MIN_LENGTH: 3,
  USERNAME_MAX_LENGTH: 30,
  
  // Field limits
  BIO_MAX_LENGTH: 500,
  COMMENT_MAX_LENGTH: 1000,
  SEARCH_QUERY_MIN_LENGTH: 1,
  SEARCH_QUERY_MAX_LENGTH: 100,
  
  // File upload
  MAX_FILE_SIZE: 5 * 1024 * 1024, // 5MB
  ALLOWED_IMAGE_TYPES: ['image/jpeg', 'image/png', 'image/webp'],
  ALLOWED_VIDEO_TYPES: ['video/mp4', 'video/webm'],
  
  // Pagination
  DEFAULT_PAGE_SIZE: 20,
  MAX_PAGE_SIZE: 100,
  MIN_PAGE_SIZE: 1,
  
  // Rate limiting
  API_RATE_LIMIT: 100, // requests per minute
  LOGIN_RATE_LIMIT: 5, // login attempts per 15 minutes
  SEARCH_RATE_LIMIT: 20 // searches per minute
} as const;

// =============================================================================
// FEATURE FLAGS
// =============================================================================

export const FEATURE_FLAGS = {
  // Core features
  ADVANCED_ANALYTICS: true,
  PLAYER_COMPARISON: true,
  LIVE_GAME_TRACKING: true,
  REAL_TIME_UPDATES: true,
  
  // Content features
  NEWS_INTEGRATION: true,
  VIDEO_HIGHLIGHTS: false,
  PODCAST_INTEGRATION: false,
  SOCIAL_FEATURES: false,
  
  // Premium features
  PREMIUM_SUBSCRIPTION: true,
  EXPORT_DATA: true,
  CUSTOM_DASHBOARDS: false,
  API_ACCESS: false,
  
  // Mobile features
  PUSH_NOTIFICATIONS: true,
  OFFLINE_MODE: false,
  BIOMETRIC_AUTH: false,
  
  // Testing features
  MOCK_DATA: process.env.NODE_ENV === 'development',
  DEBUG_MODE: process.env.NODE_ENV === 'development',
  PERFORMANCE_MONITORING: process.env.NODE_ENV === 'production'
} as const;

// =============================================================================
// UI CONSTANTS
// =============================================================================

export const UI_CONSTANTS = {
  // Breakpoints
  BREAKPOINTS: {
    MOBILE: '320px',
    TABLET: '768px',
    DESKTOP: '1024px',
    LARGE: '1440px'
  },
  
  // Colors
  COLORS: {
    PRIMARY: '#1E40AF',
    SECONDARY: '#6B7280',
    SUCCESS: '#10B981',
    WARNING: '#F59E0B',
    ERROR: '#EF4444',
    INFO: '#3B82F6'
  },
  
  // Spacing
  SPACING: {
    XS: '0.25rem',
    SM: '0.5rem',
    MD: '1rem',
    LG: '1.5rem',
    XL: '2rem',
    XXL: '3rem'
  },
  
  // Border radius
  BORDER_RADIUS: {
    NONE: '0',
    SM: '0.125rem',
    MD: '0.375rem',
    LG: '0.5rem',
    XL: '0.75rem',
    FULL: '9999px'
  },
  
  // Animation durations
  ANIMATION_DURATION: {
    FAST: '150ms',
    NORMAL: '300ms',
    SLOW: '500ms'
  }
} as const;

// =============================================================================
// DATE AND TIME CONSTANTS
// =============================================================================

export const DATE_FORMATS = {
  SHORT: 'MM/DD/YYYY',
  LONG: 'MMMM DD, YYYY',
  TIME: 'h:mm A',
  DATE_TIME: 'MM/DD/YYYY h:mm A',
  ISO: 'YYYY-MM-DDTHH:mm:ss.sssZ'
} as const;

export const TIMEZONES = {
  EASTERN: 'America/New_York',
  CENTRAL: 'America/Chicago',
  MOUNTAIN: 'America/Denver',
  PACIFIC: 'America/Los_Angeles',
  UTC: 'UTC'
} as const;

export const DATE_RANGES = {
  LAST_7_DAYS: 'last_7_days',
  LAST_30_DAYS: 'last_30_days',
  LAST_90_DAYS: 'last_90_days',
  SEASON_TO_DATE: 'season_to_date',
  LAST_SEASON: 'last_season',
  CAREER: 'career'
} as const;

// =============================================================================
// ANALYTICS CONSTANTS
// =============================================================================

export const ANALYTICS_EVENTS = {
  // User actions
  USER_LOGIN: 'user_login',
  USER_LOGOUT: 'user_logout',
  USER_REGISTER: 'user_register',
  PASSWORD_RESET: 'password_reset',
  
  // Navigation
  PAGE_VIEW: 'page_view',
  NAVIGATION_CLICK: 'navigation_click',
  SEARCH_PERFORMED: 'search_performed',
  
  // Content interactions
  PLAYER_VIEW: 'player_view',
  TEAM_VIEW: 'team_view',
  GAME_VIEW: 'game_view',
  STATS_VIEW: 'stats_view',
  
  // Features
  COMPARISON_CREATED: 'comparison_created',
  DATA_EXPORTED: 'data_exported',
  SUBSCRIPTION_CHANGED: 'subscription_changed',
  
  // Errors
  ERROR_OCCURRED: 'error_occurred',
  API_CALL_FAILED: 'api_call_failed'
} as const;

export const ANALYTICS_PROPERTIES = {
  USER_ID: 'user_id',
  SESSION_ID: 'session_id',
  PLATFORM: 'platform',
  BROWSER: 'browser',
  DEVICE_TYPE: 'device_type',
  REFERRER: 'referrer',
  CAMPAIGN: 'campaign'
} as const;

// =============================================================================
// STORAGE CONSTANTS
// =============================================================================

export const STORAGE_KEYS = {
  AUTH_TOKEN: 'statw_auth_token',
  REFRESH_TOKEN: 'statw_refresh_token',
  USER_PREFERENCES: 'statw_user_preferences',
  CACHED_DATA: 'statw_cached_data',
  ANALYTICS_DISABLED: 'statw_analytics_disabled',
  ONBOARDING_COMPLETE: 'statw_onboarding_complete'
} as const;

export const CACHE_DURATION = {
  SHORT: 5 * 60 * 1000, // 5 minutes
  MEDIUM: 30 * 60 * 1000, // 30 minutes
  LONG: 2 * 60 * 60 * 1000, // 2 hours
  VERY_LONG: 24 * 60 * 60 * 1000 // 24 hours
} as const;

// =============================================================================
// PERFORMANCE CONSTANTS
// =============================================================================

export const PERFORMANCE_THRESHOLDS = {
  API_RESPONSE_TIME: 1000, // milliseconds
  PAGE_LOAD_TIME: 3000, // milliseconds
  SMOOTH_SCROLL: 16.67, // 60fps
  ANIMATION_DURATION: 300, // milliseconds
  DEBOUNCE_DELAY: 300, // milliseconds
  THROTTLE_DELAY: 100 // milliseconds
} as const;

// =============================================================================
// DEBUG CONSTANTS
// =============================================================================

export const DEBUG_LEVELS = {
  ERROR: 0,
  WARN: 1,
  INFO: 2,
  DEBUG: 3,
  TRACE: 4
} as const;

export const LOG_CATEGORIES = {
  API: 'api',
  AUTH: 'auth',
  CACHE: 'cache',
  COMPONENT: 'component',
  PERFORMANCE: 'performance',
  ANALYTICS: 'analytics',
  ERROR: 'error'
} as const;