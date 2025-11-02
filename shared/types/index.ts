// =============================================================================
// USER TYPES
// =============================================================================

export interface User {
  id: string;
  email: string;
  username: string;
  firstName: string;
  lastName: string;
  avatar?: string;
  subscriptionTier: SubscriptionTier;
  createdAt: Date;
  updatedAt: Date;
  isVerified: boolean;
  preferences: UserPreferences;
}

export interface UserProfile {
  id: string;
  userId: string;
  bio?: string;
  favoriteTeam?: string;
  favoritePlayer?: string;
  location?: string;
  socialLinks?: {
    twitter?: string;
    instagram?: string;
    facebook?: string;
  };
  privacySettings: PrivacySettings;
}

export interface UserPreferences {
  theme: 'light' | 'dark' | 'system';
  language: string;
  timezone: string;
  notifications: {
    gameAlerts: boolean;
    statsUpdates: boolean;
    newsUpdates: boolean;
    emailDigest: boolean;
  };
  defaultView: 'stats' | 'teams' | 'players';
}

export interface PrivacySettings {
  profileVisibility: 'public' | 'friends' | 'private';
  showActivity: boolean;
  showFavorites: boolean;
}

export type SubscriptionTier = 'free' | 'basic' | 'premium' | 'enterprise';

// =============================================================================
// PLAYER TYPES
// =============================================================================

export interface Player {
  id: string;
  firstName: string;
  lastName: string;
  jerseyNumber: number;
  position: Position;
  team: Team;
  height: string; // e.g., "6'2\""
  weight: string; // e.g., "165 lbs"
  age: number;
  birthDate: Date;
  birthPlace: string;
  college?: string;
  experience: number;
  draftInfo?: {
    year: number;
    round: number;
    pick: number;
    team: string;
  };
  stats: PlayerStats;
  socialMedia?: {
    twitter?: string;
    instagram?: string;
  };
  isActive: boolean;
}

export interface PlayerStats {
  basic: BasicStats;
  advanced: AdvancedStats;
  perGame: BasicStats;
  per36Minutes: BasicStats;
  shooting: ShootingStats;
  advancedShooting: AdvancedShootingStats;
  seasonStats: SeasonStats[];
  careerStats: BasicStats;
  last10Games: BasicStats;
}

export interface BasicStats {
  games: number;
  gamesStarted: number;
  minutes: number;
  points: number;
  fieldGoals: number;
  fieldGoalAttempts: number;
  fieldGoalPercentage: number;
  threePointers: number;
  threePointAttempts: number;
  threePointPercentage: number;
  freeThrows: number;
  freeThrowAttempts: number;
  freeThrowPercentage: number;
  rebounds: number;
  offensiveRebounds: number;
  defensiveRebounds: number;
  assists: number;
  steals: number;
  blocks: number;
  turnovers: number;
  personalFouls: number;
  plusMinus: number;
}

export interface AdvancedStats {
  trueShootingPercentage: number;
  effectiveFieldGoalPercentage: number;
  turnoverPercentage: number;
  usageRate: number;
  playerImpactEstimate: number;
  winShares: number;
  boxPlusMinus: number;
  valueOverReplacementPlayer: number;
  offensiveRating: number;
  defensiveRating: number;
  pace: number;
  estimatedPossessions: number;
}

export interface ShootingStats {
  fieldGoalPercentageByDistance: {
    '0-3ft': number;
    '3-10ft': number;
    '10-16ft': number;
    '16ft-3pt': number;
    '3pt': number;
  };
  shootingChart: {
    area: string;
    attempts: number;
    makes: number;
    percentage: number;
  }[];
}

export interface AdvancedShootingStats {
  assistedFieldGoals: number;
  unassistedFieldGoals: number;
  blockedFieldGoals: number;
  contestedShots: number;
  uncontestedShots: number;
  catchAndShoot: {
    attempts: number;
    makes: number;
    percentage: number;
  };
  pullUpShooting: {
    attempts: number;
    makes: number;
    percentage: number;
  };
}

export type Position = 'PG' | 'SG' | 'SF' | 'PF' | 'C' | 'G' | 'F' | 'F/C' | 'G/F';

// =============================================================================
// TEAM TYPES
// =============================================================================

export interface Team {
  id: string;
  name: string;
  abbreviation: string;
  city: string;
  conference: Conference;
  division: Division;
  arena: string;
  founded: number;
  colors: {
    primary: string;
    secondary: string;
    accent?: string;
  };
  logo: string;
  socialMedia?: {
    twitter?: string;
    instagram?: string;
    facebook?: string;
  };
  currentRoster: Player[];
  coachingStaff: {
    headCoach: string;
    assistants: string[];
  };
  record: TeamRecord;
  stats: TeamStats;
  isActive: boolean;
}

export interface TeamRecord {
  wins: number;
  losses: number;
  winPercentage: number;
  conferenceWins: number;
  conferenceLosses: number;
  homeRecord: {
    wins: number;
    losses: number;
  };
  awayRecord: {
    wins: number;
    losses: number;
  };
  streak: {
    type: 'W' | 'L';
    length: number;
  };
  lastTenGames: {
    wins: number;
    losses: number;
  };
}

export interface TeamStats {
  offensive: TeamOffensiveStats;
  defensive: TeamDefensiveStats;
  rebounding: TeamReboundingStats;
  shooting: TeamShootingStats;
  advanced: TeamAdvancedStats;
}

export interface TeamOffensiveStats {
  points: number;
  pointsPerGame: number;
  fieldGoals: number;
  fieldGoalPercentage: number;
  threePointers: number;
  threePointPercentage: number;
  freeThrows: number;
  freeThrowPercentage: number;
  assists: number;
  turnovers: number;
  turnoverPercentage: number;
  pace: number;
}

export interface TeamDefensiveStats {
  pointsAllowed: number;
  pointsAllowedPerGame: number;
  fieldGoalPercentageAllowed: number;
  threePointPercentageAllowed: number;
  steals: number;
  blocks: number;
  forcedTurnovers: number;
  rebounds: number;
  defensiveRebounds: number;
}

export interface TeamReboundingStats {
  rebounds: number;
  offensiveRebounds: number;
  defensiveRebounds: number;
  reboundPercentage: number;
  reboundMargin: number;
}

export interface TeamShootingStats {
  fieldGoalPercentageByDistance: {
    '0-3ft': number;
    '3-10ft': number;
    '10-16ft': number;
    '16ft-3pt': number;
    '3pt': number;
  };
  assistedFieldGoals: number;
  contestedShots: number;
  uncontestedShots: number;
}

export interface TeamAdvancedStats {
  offensiveRating: number;
  defensiveRating: number;
  netRating: number;
  pace: number;
  estimatedPossessions: number;
  effectiveFieldGoalPercentage: number;
  trueShootingPercentage: number;
  turnoverPercentage: number;
  offensiveReboundPercentage: number;
  defensiveReboundPercentage: number;
  freeThrowRate: number;
  threePointRate: number;
}

export type Conference = 'Eastern' | 'Western';
export type Division = 'Atlantic' | 'Central' | 'Southeast' | 'Northwest' | 'Pacific' | 'Southwest';

// =============================================================================
// GAME TYPES
// =============================================================================

export interface Game {
  id: string;
  gameNumber: number;
  homeTeam: Team;
  awayTeam: Team;
  homeScore: number;
  awayScore: number;
  status: GameStatus;
  date: Date;
  venue: string;
  attendance: number;
  gameType: GameType;
  season: string;
  quarter: Quarter | null;
  timeRemaining: string;
  officials: string[];
  notes?: string;
  boxScore: BoxScore;
  playByPlay: PlayByPlayEntry[];
}

export interface BoxScore {
  homeTeam: {
    team: Team;
    players: PlayerGameStats[];
    totals: BasicStats;
  };
  awayTeam: {
    team: Team;
    players: PlayerGameStats[];
    totals: BasicStats;
  };
}

export interface PlayerGameStats {
  player: Player;
  minutes: number;
  fieldGoals: number;
  fieldGoalAttempts: number;
  threePointers: number;
  threePointAttempts: number;
  freeThrows: number;
  freeThrowAttempts: number;
  rebounds: number;
  assists: number;
  steals: number;
  blocks: number;
  turnovers: number;
  personalFouls: number;
  points: number;
  plusMinus: number;
  started: boolean;
}

export interface PlayByPlayEntry {
  id: string;
  quarter: Quarter;
  time: string;
  eventType: PlayByPlayEventType;
  description: string;
  player?: Player;
  team?: Team;
  value?: number;
  location?: {
    x: number;
    y: number;
  };
}

export interface Quarter {
  number: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;
  timeRemaining: string;
  isActive: boolean;
}

export type GameStatus = 
  | 'scheduled' 
  | 'pre_game' 
  | 'live' 
  | 'halftime' 
  | 'game_over' 
  | 'postponed' 
  | 'cancelled';

export type GameType = 'regular_season' | 'playoffs' | 'preseason' | 'all_star';

export type PlayByPlayEventType = 
  | 'basket'
  | 'free_throw'
  | 'three_pointer'
  | 'block'
  | 'steal'
  | 'turnover'
  | 'foul'
  | 'substitution'
  | 'timeout'
  | 'jump_ball';

// =============================================================================
// STATISTICS TYPES
// =============================================================================

export interface SeasonStats {
  season: string;
  type: 'regular' | 'playoffs' | 'preseason';
  games: number;
  stats: BasicStats;
  advanced: AdvancedStats;
  team: Team;
  rankings?: StatRankings;
}

export interface StatRankings {
  pointsPerGame?: number;
  reboundsPerGame?: number;
  assistsPerGame?: number;
  fieldGoalPercentage?: number;
  threePointPercentage?: number;
  freeThrowPercentage?: number;
  stealsPerGame?: number;
  blocksPerGame?: number;
  minutesPerGame?: number;
  playerEfficiencyRating?: number;
  winShares?: number;
}

export interface ComparisonData {
  player1: Player | string;
  player2: Player | string;
  statCategories: string[];
  seasons?: string[];
  gamesType: 'regular' | 'playoffs' | 'both';
}

export interface ComparisonResult {
  player1: {
    player: Player;
    stats: {
      [key: string]: {
        value: number;
        percentile?: number;
        season: string;
      };
    };
  };
  player2: {
    player: Player;
    stats: {
      [key: string]: {
        value: number;
        percentile?: number;
        season: string;
      };
    };
  };
  winner: {
    category: string;
    player: string;
    margin: number;
  }[];
  overall: 'player1' | 'player2' | 'tie';
}

// =============================================================================
// API RESPONSE TYPES
// =============================================================================

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  errors?: ApiError[];
  timestamp: string;
  requestId: string;
}

export interface ApiError {
  code: string;
  message: string;
  field?: string;
  details?: Record<string, any>;
}

export interface PaginatedResponse<T> extends ApiResponse<T[]> {
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
    hasNext: boolean;
    hasPrev: boolean;
  };
}

export interface ApiRequestParams {
  page?: number;
  limit?: number;
  sort?: string;
  order?: 'asc' | 'desc';
  filters?: Record<string, any>;
  search?: string;
}

// =============================================================================
// AUTHENTICATION TYPES
// =============================================================================

export interface AuthState {
  user: User | null;
  token: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  lastActivity: Date;
}

export interface LoginCredentials {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterCredentials {
  email: string;
  password: string;
  confirmPassword: string;
  firstName: string;
  lastName: string;
  username: string;
  agreeToTerms: boolean;
}

export interface TokenPayload {
  userId: string;
  email: string;
  subscriptionTier: SubscriptionTier;
  exp: number;
  iat: number;
}

export interface RefreshTokenResponse {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
}

// =============================================================================
// FORM AND VALIDATION TYPES
// =============================================================================

export interface FormField {
  name: string;
  value: any;
  label: string;
  type: string;
  required: boolean;
  validation: ValidationRule[];
}

export interface ValidationRule {
  type: 'required' | 'email' | 'minLength' | 'maxLength' | 'pattern' | 'custom';
  value?: any;
  message: string;
}

export interface FormError {
  field: string;
  message: string;
}

export interface FormState {
  isSubmitting: boolean;
  isDirty: boolean;
  isValid: boolean;
  errors: FormError[];
  touched: Record<string, boolean>;
}

// =============================================================================
// SEARCH AND FILTER TYPES
// =============================================================================

export interface SearchFilters {
  query?: string;
  position?: Position[];
  team?: string[];
  conference?: Conference[];
  minAge?: number;
  maxAge?: number;
  minExperience?: number;
  maxExperience?: number;
  isActive?: boolean;
}

export interface SortOption {
  field: string;
  label: string;
  direction: 'asc' | 'desc';
}

export interface SearchState {
  filters: SearchFilters;
  sort: SortOption;
  page: number;
  limit: number;
  totalResults: number;
}

// =============================================================================
// ANALYTICS AND TRACKING TYPES
// =============================================================================

export interface AnalyticsEvent {
  id: string;
  userId?: string;
  sessionId: string;
  event: string;
  properties: Record<string, any>;
  timestamp: Date;
  platform: 'web' | 'mobile';
}

export interface UserActivity {
  userId: string;
  action: string;
  timestamp: Date;
  details: Record<string, any>;
  ipAddress?: string;
  userAgent?: string;
}

// =============================================================================
// NOTIFICATION TYPES
// =============================================================================

export interface Notification {
  id: string;
  userId: string;
  type: NotificationType;
  title: string;
  message: string;
  data?: Record<string, any>;
  isRead: boolean;
  createdAt: Date;
  expiresAt?: Date;
}

export type NotificationType = 
  | 'game_starting'
  | 'game_ending'
  | 'score_update'
  | 'player_news'
  | 'team_news'
  | 'stats_update'
  | 'promotion'
  | 'security_alert'
  | 'system_maintenance';

// =============================================================================
// UTILITY TYPES
// =============================================================================

export type Optional<T, K extends keyof T> = Omit<T, K> & Partial<Pick<T, K>>;
export type RequiredKeys<T> = { [K in keyof T]-?: {} extends Pick<T, K> ? never : K }[keyof T];
export type OptionalKeys<T> = { [K in keyof T]-?: {} extends Pick<T, K> ? K : never }[keyof T];
export type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P];
};

export interface Entity<T> {
  id: T;
  [key: string]: any;
}

export interface Repository<T> {
  findById(id: string): Promise<T | null>;
  findMany(params?: Partial<T>): Promise<T[]>;
  create(data: Omit<T, 'id'>): Promise<T>;
  update(id: string, data: Partial<T>): Promise<T>;
  delete(id: string): Promise<boolean>;
}