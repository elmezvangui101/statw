import {
  Player,
  PlayerStats,
  BasicStats,
  AdvancedStats,
  Team,
  TeamStats,
  Game,
  ApiResponse,
  PaginatedResponse,
  ValidationRule,
  FormError,
  Position,
  Conference,
  Division
} from '../types';
import {
  WNBA_TEAMS,
  POSITION_FULL_NAMES,
  VALIDATION_RULES,
  DATE_FORMATS
} from '../constants';

// =============================================================================
// DATA FORMATTING UTILITIES
// =============================================================================

/**
 * Format player name for display
 */
export const formatPlayerName = (player: Player | { firstName: string; lastName: string }): string => {
  const firstInitial = player.firstName.charAt(0).toUpperCase();
  const lastInitial = player.lastName.charAt(0).toUpperCase();
  return `${firstInitial}. ${lastInitial}.`;
};

/**
 * Format team name for display
 */
export const formatTeamName = (team: Team | { name: string; city: string }): string => {
  return team.name || `${team.city} Team`;
};

/**
 * Format jersey number with leading zero if needed
 */
export const formatJerseyNumber = (number: number): string => {
  return number.toString().padStart(2, '0');
};

/**
 * Format height from string format
 */
export const formatHeight = (height: string): string => {
  return height.replace(/(\d+)'(\d+)"/, '$1\'$2"');
};

/**
 * Format weight from string format
 */
export const formatWeight = (weight: string): string => {
  return weight.replace(/(\d+)\s*lbs/, '$1 lbs');
};

/**
 * Format percentage with % symbol
 */
export const formatPercentage = (value: number | null | undefined, decimals: number = 1): string => {
  if (value === null || value === undefined) return '-';
  return `${(value * 100).toFixed(decimals)}%`;
};

/**
 * Format decimal as percentage string
 */
export const formatDecimalPercentage = (value: number | null | undefined, decimals: number = 1): string => {
  if (value === null || value === undefined) return '-';
  return `${value.toFixed(decimals)}%`;
};

/**
 * Format number with thousands separator
 */
export const formatNumber = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  return new Intl.NumberFormat('en-US').format(value);
};

/**
 * Format decimal number with specified decimals
 */
export const formatDecimal = (value: number | null | undefined, decimals: number = 1): string => {
  if (value === null || value === undefined) return '-';
  return value.toFixed(decimals);
};

/**
 * Format large numbers with K/M suffixes
 */
export const formatLargeNumber = (value: number | null | undefined): string => {
  if (value === null || value === undefined) return '-';
  
  if (value >= 1000000) {
    return `${(value / 1000000).toFixed(1)}M`;
  } else if (value >= 1000) {
    return `${(value / 1000).toFixed(1)}K`;
  }
  return formatNumber(value);
};

/**
 * Format record as W-L
 */
export const formatRecord = (wins: number, losses: number): string => {
  return `${wins}-${losses}`;
};

/**
 * Format streak
 */
export const formatStreak = (type: 'W' | 'L', length: number): string => {
  if (length === 0) return '-';
  return `${type}${length}`;
};

/**
 * Format timezone abbreviation
 */
export const formatTimezone = (timezone: string): string => {
  const timezoneMap: Record<string, string> = {
    'America/New_York': 'ET',
    'America/Chicago': 'CT',
    'America/Denver': 'MT',
    'America/Los_Angeles': 'PT',
    'UTC': 'UTC'
  };
  return timezoneMap[timezone] || timezone;
};

// =============================================================================
// DATE AND TIME UTILITIES
// =============================================================================

/**
 * Format date to readable string
 */
export const formatDate = (date: Date | string, format: keyof typeof DATE_FORMATS = 'SHORT'): string => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  
  switch (format) {
    case 'SHORT':
      return dateObj.toLocaleDateString('en-US', { 
        month: '2-digit', 
        day: '2-digit', 
        year: 'numeric' 
      });
    case 'LONG':
      return dateObj.toLocaleDateString('en-US', { 
        year: 'numeric',
        month: 'long', 
        day: 'numeric' 
      });
    case 'TIME':
      return dateObj.toLocaleTimeString('en-US', {
        hour: 'numeric',
        minute: '2-digit'
      });
    case 'DATE_TIME':
      return dateObj.toLocaleString('en-US', {
        month: '2-digit',
        day: '2-digit',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit'
      });
    default:
      return dateObj.toLocaleDateString('en-US');
  }
};

/**
 * Format relative time (e.g., "2 hours ago")
 */
export const formatRelativeTime = (date: Date | string): string => {
  const now = new Date();
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const diffInSeconds = Math.floor((now.getTime() - dateObj.getTime()) / 1000);

  if (diffInSeconds < 60) {
    return 'just now';
  } else if (diffInSeconds < 3600) {
    const minutes = Math.floor(diffInSeconds / 60);
    return `${minutes} minute${minutes > 1 ? 's' : ''} ago`;
  } else if (diffInSeconds < 86400) {
    const hours = Math.floor(diffInSeconds / 3600);
    return `${hours} hour${hours > 1 ? 's' : ''} ago`;
  } else if (diffInSeconds < 604800) {
    const days = Math.floor(diffInSeconds / 86400);
    return `${days} day${days > 1 ? 's' : ''} ago`;
  } else {
    return formatDate(dateObj, 'SHORT');
  }
};

/**
 * Get current season string (e.g., "2024-25")
 */
export const getCurrentSeason = (): string => {
  const now = new Date();
  const year = now.getFullYear();
  const month = now.getMonth() + 1; // 0-based, so add 1
  
  // WNBA season typically runs from May to October
  if (month >= 5 && month <= 12) {
    return `${year}-${(year + 1).toString().slice(-2)}`;
  } else {
    return `${year - 1}-${year.toString().slice(-2)}`;
  }
};

/**
 * Get season from date
 */
export const getSeasonFromDate = (date: Date | string): string => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const year = dateObj.getFullYear();
  const month = dateObj.getMonth() + 1;
  
  if (month >= 5) {
    return `${year}-${(year + 1).toString().slice(-2)}`;
  } else {
    return `${year - 1}-${year.toString().slice(-2)}`;
  }
};

/**
 * Check if date is during regular season
 */
export const isRegularSeason = (date: Date | string): boolean => {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  const month = dateObj.getMonth() + 1;
  return month >= 5 && month <= 10;
};

/**
 * Get game status display text
 */
export const getGameStatusText = (status: string, time?: string): string => {
  const statusMap: Record<string, string> = {
    'scheduled': 'Scheduled',
    'pre_game': 'Pre-Game',
    'live': time ? `${time} - Live` : 'Live',
    'halftime': 'Halftime',
    'game_over': 'Final',
    'postponed': 'Postponed',
    'cancelled': 'Cancelled'
  };
  return statusMap[status] || status;
};

/**
 * Convert game time to display format
 */
export const formatGameTime = (time: string | null): string => {
  if (!time) return '--:--';
  return time;
};

// =============================================================================
// STATISTICAL CALCULATION HELPERS
// =============================================================================

/**
 * Calculate field goal percentage
 */
export const calculateFieldGoalPercentage = (made: number, attempts: number): number => {
  if (attempts === 0) return 0;
  return made / attempts;
};

/**
 * Calculate three-point percentage
 */
export const calculateThreePointPercentage = (made: number, attempts: number): number => {
  if (attempts === 0) return 0;
  return made / attempts;
};

/**
 * Calculate free throw percentage
 */
export const calculateFreeThrowPercentage = (made: number, attempts: number): number => {
  if (attempts === 0) return 0;
  return made / attempts;
};

/**
 * Calculate true shooting percentage
 */
export const calculateTrueShootingPercentage = (
  points: number,
  fieldGoalAttempts: number,
  freeThrowAttempts: number
): number => {
  const totalShootingAttempts = fieldGoalAttempts + 0.44 * freeThrowAttempts;
  if (totalShootingAttempts === 0) return 0;
  return points / (2 * totalShootingAttempts);
};

/**
 * Calculate effective field goal percentage
 */
export const calculateEffectiveFieldGoalPercentage = (
  fieldGoalsMade: number,
  threePointersMade: number,
  fieldGoalAttempts: number
): number => {
  if (fieldGoalAttempts === 0) return 0;
  return (fieldGoalsMade + 0.5 * threePointersMade) / fieldGoalAttempts;
};

/**
 * Calculate turnover percentage
 */
export const calculateTurnoverPercentage = (
  turnovers: number,
  minutes: number,
  estimatedPossessions: number
): number => {
  if (estimatedPossessions === 0) return 0;
  return (turnovers / estimatedPossessions) * 100;
};

/**
 * Calculate usage rate
 */
export const calculateUsageRate = (
  minutes: number,
  fieldGoalAttempts: number,
  freeThrowAttempts: number,
  turnovers: number,
  teamMinutes: number,
  teamFieldGoalAttempts: number,
  teamFreeThrowAttempts: number,
  teamTurnovers: number
): number => {
  const playerPossessions = fieldGoalAttempts + 0.44 * freeThrowAttempts + turnovers;
  const teamPossessions = teamFieldGoalAttempts + 0.44 * teamFreeThrowAttempts + teamTurnovers;
  
  if (teamPossessions === 0 || teamMinutes === 0) return 0;
  return ((playerPossessions / (teamMinutes / 5)) / teamPossessions) * 100;
};

/**
 * Calculate offensive rating
 */
export const calculateOffensiveRating = (
  points: number,
  fieldGoalAttempts: number,
  freeThrowAttempts: number,
  turnovers: number,
  offensiveRebounds: number,
  minutes: number,
  estimatedPossessions: number
): number => {
  const possessions = fieldGoalAttempts + freeThrowAttempts * 0.44 + turnovers - offensiveRebounds;
  if (possessions === 0 || minutes === 0) return 0;
  return (points / possessions) * 100;
};

/**
 * Calculate defensive rating (simplified)
 */
export const calculateDefensiveRating = (
  opponentPoints: number,
  opponentFieldGoalAttempts: number,
  opponentTurnovers: number,
  defensiveRebounds: number,
  opponentOffensiveRebounds: number,
  minutes: number,
  opponentEstimatedPossessions: number
): number => {
  const possessions = opponentFieldGoalAttempts + opponentTurnovers - opponentOffensiveRebounds;
  if (possessions === 0 || minutes === 0) return 0;
  return (opponentPoints / possessions) * 100;
};

/**
 * Calculate win shares
 */
export const calculateWinShares = (
  pointsProduced: number,
  offensiveRating: number,
  defensiveRating: number,
  minutes: number,
  teamWins: number,
  teamLosses: number
): number => {
  // Simplified calculation - real implementation is more complex
  if (minutes === 0) return 0;
  const paceAdjustment = 1;
  const efficiencyDifference = offensiveRating - 100;
  return (pointsProduced * paceAdjustment * efficiencyDifference) / 1000;
};

/**
 * Calculate player efficiency rating
 */
export const calculatePlayerEfficiencyRating = (stats: BasicStats): number => {
  const {
    points, fieldGoals, fieldGoalAttempts, threePointers, threePointAttempts,
    freeThrows, freeThrowAttempts, rebounds, assists, steals, blocks,
    turnovers, personalFouls, minutes
  } = stats;
  
  if (minutes === 0) return 0;
  
  const positiveStats = points + rebounds + assists + steals + blocks;
  const negativeStats = turnovers + personalFouls + (fieldGoalAttempts - fieldGoals) + (freeThrowAttempts - freeThrows);
  const efficiency = (positiveStats - negativeStats) / minutes;
  
  return efficiency;
};

/**
 * Calculate points per game
 */
export const calculatePointsPerGame = (points: number, games: number): number => {
  if (games === 0) return 0;
  return points / games;
};

/**
 * Calculate per-36-minute stats
 */
export const calculatePer36Minutes = (stats: BasicStats): BasicStats => {
  const { minutes, ...otherStats } = stats;
  
  if (minutes === 0) {
    return {
      ...otherStats,
      minutes: 0,
      fieldGoalPercentage: 0,
      threePointPercentage: 0,
      freeThrowPercentage: 0
    };
  }
  
  const minutesMultiplier = 36 / minutes;
  const per36: any = {};
  
  for (const [key, value] of Object.entries(stats)) {
    if (key === 'minutes') {
      per36[key] = 36;
    } else if (typeof value === 'number') {
      per36[key] = value * minutesMultiplier;
    } else {
      per36[key] = value; // Keep percentages as-is
    }
  }
  
  return per36 as BasicStats;
};

/**
 * Calculate percentile rank for a stat value
 */
export const calculatePercentileRank = (value: number, values: number[]): number => {
  if (values.length === 0) return 0;
  
  const sortedValues = [...values].sort((a, b) => a - b);
  const index = sortedValues.findIndex(v => v >= value);
  
  if (index === -1) return 100;
  return (index / (sortedValues.length - 1)) * 100;
};

/**
 * Calculate team record
 */
export const calculateTeamRecord = (wins: number, losses: number): number => {
  const totalGames = wins + losses;
  if (totalGames === 0) return 0;
  return wins / totalGames;
};

/**
 * Calculate season rankings
 */
export const calculateSeasonRankings = <T extends { [key: string]: number }>(
  players: Array<{ player: Player; stats: T }>,
  statKey: keyof T
): Array<{ player: Player; rank: number; value: number; percentile: number }> => {
  return players
    .map(({ player, stats }) => ({
      player,
      value: stats[statKey] as number,
      statKey
    }))
    .filter(item => item.value !== undefined && item.value > 0)
    .sort((a, b) => b.value - a.value)
    .map((item, index, array) => ({
      ...item,
      rank: index + 1,
      percentile: ((array.length - index) / array.length) * 100
    }));
};

// =============================================================================
// VALIDATION HELPERS
// =============================================================================

/**
 * Validate email address
 */
export const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
};

/**
 * Validate password strength
 */
export const isValidPassword = (password: string): { isValid: boolean; errors: string[] } => {
  const errors: string[] = [];
  
  if (password.length < VALIDATION_RULES.PASSWORD_MIN_LENGTH) {
    errors.push(`Password must be at least ${VALIDATION_RULES.PASSWORD_MIN_LENGTH} characters long`);
  }
  
  if (VALIDATION_RULES.PASSWORD_REQUIRE_UPPERCASE && !/[A-Z]/.test(password)) {
    errors.push('Password must contain at least one uppercase letter');
  }
  
  if (VALIDATION_RULES.PASSWORD_REQUIRE_LOWERCASE && !/[a-z]/.test(password)) {
    errors.push('Password must contain at least one lowercase letter');
  }
  
  if (VALIDATION_RULES.PASSWORD_REQUIRE_NUMBERS && !/\d/.test(password)) {
    errors.push('Password must contain at least one number');
  }
  
  if (VALIDATION_RULES.PASSWORD_REQUIRE_SPECIAL_CHARS && !/[!@#$%^&*(),.?":{}|<>]/.test(password)) {
    errors.push('Password must contain at least one special character');
  }
  
  return {
    isValid: errors.length === 0,
    errors
  };
};

/**
 * Validate username
 */
export const isValidUsername = (username: string): boolean => {
  const usernameRegex = /^[a-zA-Z0-9_]{3,30}$/;
  return usernameRegex.test(username);
};

/**
 * Validate jersey number
 */
export const isValidJerseyNumber = (number: number): boolean => {
  return number >= 0 && number <= 99;
};

/**
 * Validate phone number
 */
export const isValidPhoneNumber = (phone: string): boolean => {
  const phoneRegex = /^\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}$/;
  return phoneRegex.test(phone);
};

/**
 * Validate form field
 */
export const validateField = (value: any, rules: ValidationRule[]): string | null => {
  for (const rule of rules) {
    switch (rule.type) {
      case 'required':
        if (!value || (typeof value === 'string' && value.trim() === '')) {
          return rule.message;
        }
        break;
      case 'email':
        if (value && !isValidEmail(value)) {
          return rule.message;
        }
        break;
      case 'minLength':
        if (value && value.length < rule.value) {
          return rule.message;
        }
        break;
      case 'maxLength':
        if (value && value.length > rule.value) {
          return rule.message;
        }
        break;
      case 'pattern':
        if (value && !new RegExp(rule.value).test(value)) {
          return rule.message;
        }
        break;
      default:
        break;
    }
  }
  return null;
};

/**
 * Validate entire form
 */
export const validateForm = (
  data: Record<string, any>,
  fieldValidations: Record<string, ValidationRule[]>
): FormError[] => {
  const errors: FormError[] = [];
  
  for (const [field, value] of Object.entries(data)) {
    const rules = fieldValidations[field];
    if (rules) {
      const error = validateField(value, rules);
      if (error) {
        errors.push({ field, message: error });
      }
    }
  }
  
  return errors;
};

/**
 * Sanitize string input
 */
export const sanitizeString = (input: string): string => {
  return input.trim().replace(/[<>]/g, '');
};

/**
 * Sanitize numeric input
 */
export const sanitizeNumber = (input: string): number => {
  const sanitized = input.replace(/[^0-9.-]/g, '');
  return parseFloat(sanitized) || 0;
};

/**
 * Validate API response
 */
export const isValidApiResponse = <T>(response: any): response is ApiResponse<T> => {
  return (
    typeof response === 'object' &&
    response !== null &&
    typeof response.success === 'boolean' &&
    typeof response.data === 'object' &&
    typeof response.timestamp === 'string' &&
    typeof response.requestId === 'string'
  );
};

/**
 * Validate paginated response
 */
export const isValidPaginatedResponse = <T>(response: any): response is PaginatedResponse<T> => {
  return (
    isValidApiResponse<T[]>(response) &&
    typeof response.pagination === 'object' &&
    typeof response.pagination.page === 'number' &&
    typeof response.pagination.limit === 'number' &&
    typeof response.pagination.total === 'number' &&
    typeof response.pagination.totalPages === 'number'
  );
};

// =============================================================================
// TYPE GUARDS
// =============================================================================

/**
 * Check if value is a valid Player
 */
export const isPlayer = (value: any): value is Player => {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof value.id === 'string' &&
    typeof value.firstName === 'string' &&
    typeof value.lastName === 'string' &&
    typeof value.jerseyNumber === 'number' &&
    typeof value.position === 'string'
  );
};

/**
 * Check if value is a valid Team
 */
export const isTeam = (value: any): value is Team => {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof value.id === 'string' &&
    typeof value.name === 'string' &&
    typeof value.abbreviation === 'string' &&
    typeof value.city === 'string'
  );
};

/**
 * Check if value is a valid Game
 */
export const isGame = (value: any): value is Game => {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof value.id === 'string' &&
    typeof value.gameNumber === 'number' &&
    typeof value.date === 'object' &&
    typeof value.status === 'string'
  );
};

/**
 * Check if position is valid
 */
export const isValidPosition = (position: any): position is Position => {
  return Object.values(POSITION_FULL_NAMES).includes(position) || 
         Object.keys(POSITION_FULL_NAMES).includes(position);
};

/**
 * Check if conference is valid
 */
export const isValidConference = (conference: any): conference is Conference => {
  return conference === 'Eastern' || conference === 'Western';
};

/**
 * Check if division is valid
 */
export const isValidDivision = (division: any): division is Division => {
  return ['Atlantic', 'Central', 'Southeast', 'Northwest', 'Pacific', 'Southwest'].includes(division);
};

/**
 * Check if stats object is valid
 */
export const isValidStats = (stats: any): stats is BasicStats => {
  const requiredFields = ['games', 'minutes', 'points', 'fieldGoals', 'fieldGoalAttempts', 'rebounds', 'assists'];
  return (
    typeof stats === 'object' &&
    stats !== null &&
    requiredFields.every(field => typeof stats[field] === 'number')
  );
};

/**
 * Check if number is positive
 */
export const isPositiveNumber = (value: any): boolean => {
  return typeof value === 'number' && value > 0;
};

/**
 * Check if percentage is valid
 */
export const isValidPercentage = (value: any): boolean => {
  return typeof value === 'number' && value >= 0 && value <= 1;
};

/**
 * Check if game status is valid
 */
export const isValidGameStatus = (status: any): boolean => {
  const validStatuses = ['scheduled', 'pre_game', 'live', 'halftime', 'game_over', 'postponed', 'cancelled'];
  return validStatuses.includes(status);
};

/**
 * Check if subscription tier is valid
 */
export const isValidSubscriptionTier = (tier: any): boolean => {
  return ['free', 'basic', 'premium', 'enterprise'].includes(tier);
};

/**
 * Check if date string is valid
 */
export const isValidDateString = (dateString: any): boolean => {
  const date = new Date(dateString);
  return !isNaN(date.getTime()) && date.toString() !== 'Invalid Date';
};

/**
 * Check if value is defined and not null
 */
export const isDefined = <T>(value: T | null | undefined): value is T => {
  return value !== null && value !== undefined;
};

/**
 * Check if array is not empty
 */
export const isNonEmptyArray = <T>(array: T[] | null | undefined): array is T[] => {
  return Array.isArray(array) && array.length > 0;
};

/**
 * Check if string is empty or whitespace
 */
export const isEmptyString = (value: any): boolean => {
  return typeof value === 'string' && value.trim() === '';
};

/**
 * Check if object has required properties
 */
export const hasRequiredProps = <T extends Record<string, any>>(
  obj: any,
  requiredProps: (keyof T)[]
): obj is T => {
  return (
    typeof obj === 'object' &&
    obj !== null &&
    requiredProps.every(prop => prop in obj)
  );
};

// =============================================================================
// ARRAY AND OBJECT UTILITIES
// =============================================================================

/**
 * Remove duplicates from array
 */
export const removeDuplicates = <T>(array: T[], keyFn?: (item: T) => any): T[] => {
  if (!keyFn) {
    return [...new Set(array)];
  }
  
  const seen = new Set();
  return array.filter(item => {
    const key = keyFn(item);
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
};

/**
 * Group array by key
 */
export const groupBy = <T, K extends keyof any>(
  array: T[],
  keyFn: (item: T) => K
): Record<K, T[]> => {
  return array.reduce((groups, item) => {
    const key = keyFn(item);
    if (!groups[key]) {
      groups[key] = [];
    }
    groups[key].push(item);
    return groups;
  }, {} as Record<K, T[]>);
};

/**
 * Sort array by multiple criteria
 */
export const sortBy = <T>(
  array: T[],
  ...criteria: Array<keyof T | ((item: T) => any)>
): T[] => {
  return [...array].sort((a, b) => {
    for (const criterion of criteria) {
      const aVal = typeof criterion === 'function' ? criterion(a) : a[criterion];
      const bVal = typeof criterion === 'function' ? criterion(b) : b[criterion];
      
      if (aVal < bVal) return -1;
      if (aVal > bVal) return 1;
    }
    return 0;
  });
};

/**
 * Get top N items from array
 */
export const getTopN = <T>(array: T[], n: number, keyFn?: (item: T) => number): T[] => {
  if (!keyFn) {
    return array.slice(0, n);
  }
  
  return [...array]
    .sort((a, b) => keyFn(b) - keyFn(a))
    .slice(0, n);
};

/**
 * Calculate sum of array values
 */
export const sum = (array: number[]): number => {
  return array.reduce((total, value) => total + value, 0);
};

/**
 * Calculate average of array values
 */
export const average = (array: number[]): number => {
  if (array.length === 0) return 0;
  return sum(array) / array.length;
};

/**
 * Calculate median of array values
 */
export const median = (array: number[]): number => {
  if (array.length === 0) return 0;
  
  const sorted = [...array].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  
  if (sorted.length % 2 === 0) {
    return (sorted[middle - 1] + sorted[middle]) / 2;
  } else {
    return sorted[middle];
  }
};

/**
 * Deep clone object
 */
export const deepClone = <T>(obj: T): T => {
  if (obj === null || typeof obj !== 'object') {
    return obj;
  }
  
  if (obj instanceof Date) {
    return new Date(obj.getTime()) as T;
  }
  
  if (Array.isArray(obj)) {
    return obj.map(item => deepClone(item)) as T;
  }
  
  const cloned = {} as T;
  for (const key in obj) {
    if (obj.hasOwnProperty(key)) {
      cloned[key] = deepClone(obj[key]);
    }
  }
  
  return cloned;
};

/**
 * Safe object property access
 */
export const getSafe = <T>(obj: any, path: string, defaultValue: T): T => {
  const keys = path.split('.');
  let current = obj;
  
  for (const key of keys) {
    if (current === null || current === undefined || !(key in current)) {
      return defaultValue;
    }
    current = current[key];
  }
  
  return current === undefined ? defaultValue : current;
};

/**
 * Check if objects are equal
 */
export const isEqual = (a: any, b: any): boolean => {
  if (a === b) return true;
  
  if (a === null || b === null) return false;
  if (typeof a !== typeof b) return false;
  
  if (typeof a !== 'object') return a === b;
  
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false;
    
    for (let i = 0; i < a.length; i++) {
      if (!isEqual(a[i], b[i])) return false;
    }
    
    return true;
  }
  
  const keysA = Object.keys(a);
  const keysB = Object.keys(b);
  
  if (keysA.length !== keysB.length) return false;
  
  for (const key of keysA) {
    if (!keysB.includes(key)) return false;
    if (!isEqual(a[key], b[key])) return false;
  }
  
  return true;
};

// =============================================================================
// DOM AND BROWSER UTILITIES
// =============================================================================

/**
 * Check if running in browser
 */
export const isBrowser = (): boolean => {
  return typeof window !== 'undefined' && typeof document !== 'undefined';
};

/**
 * Check if device is mobile
 */
export const isMobile = (): boolean => {
  return isBrowser() && window.innerWidth <= 768;
};

/**
 * Debounce function
 */
export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  delay: number
): ((...args: Parameters<T>) => void) => {
  let timeoutId: NodeJS.Timeout;
  
  return (...args: Parameters<T>) => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => func(...args), delay);
  };
};

/**
 * Throttle function
 */
export const throttle = <T extends (...args: any[]) => any>(
  func: T,
  delay: number
): ((...args: Parameters<T>) => void) => {
  let lastCall = 0;
  
  return (...args: Parameters<T>) => {
    const now = Date.now();
    if (now - lastCall >= delay) {
      lastCall = now;
      func(...args);
    }
  };
};

/**
 * Generate unique ID
 */
export const generateId = (): string => {
  return Date.now().toString(36) + Math.random().toString(36).substr(2);
};

/**
 * Copy text to clipboard
 */
export const copyToClipboard = async (text: string): Promise<boolean> => {
  if (!isBrowser()) return false;
  
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Fallback for older browsers
    const textArea = document.createElement('textarea');
    textArea.value = text;
    document.body.appendChild(textArea);
    textArea.select();
    const success = document.execCommand('copy');
    document.body.removeChild(textArea);
    return success;
  }
};

/**
 * Download data as file
 */
export const downloadAsFile = (data: string, filename: string, type: string = 'text/plain'): void => {
  if (!isBrowser()) return;
  
  const blob = new Blob([data], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  
  URL.revokeObjectURL(url);
};