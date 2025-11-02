'use client';

import { useState, useEffect, Suspense } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { X, Download, Share2, Plus } from 'lucide-react';
import apiClient from '@/lib/api';
import { Player } from '@/types';
import PlayerSearch from '@/components/player/PlayerSearch';

const CURRENT_SEASON = 2024;

const statCategories = [
  { id: 'overview', name: 'Overview', stats: ['points_per_game', 'rebounds_per_game', 'assists_per_game', 'minutes_per_game'] },
  { id: 'shooting', name: 'Shooting', stats: ['field_goal_percentage', 'three_point_percentage', 'free_throw_percentage', 'true_shooting_percentage'] },
  { id: 'advanced', name: 'Advanced', stats: ['player_efficiency_rating', 'usage_rate', 'offensive_rating', 'defensive_rating'] },
];

function ComparePageContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [selectedPlayers, setSelectedPlayers] = useState<Player[]>([]);
  const [season, setSeason] = useState(CURRENT_SEASON);
  const [activeCategory, setActiveCategory] = useState('overview');
  const [showPlayerSearch, setShowPlayerSearch] = useState(false);

  // Load players from URL params
  useEffect(() => {
    const playerIdsParam = searchParams.get('players');
    if (playerIdsParam) {
      const playerIds = playerIdsParam.split(',').map(Number);
      // Fetch players by IDs
      playerIds.forEach(async (id) => {
        try {
          const profile = await apiClient.getPlayerProfile(id, season);
          setSelectedPlayers(prev => {
            if (!prev.find(p => p.id === id)) {
              return [...prev, profile.player];
            }
            return prev;
          });
        } catch (error) {
          console.error(`Failed to load player ${id}:`, error);
        }
      });
    }
  }, [searchParams, season]);

  // Fetch comparison data
  const { data: comparisonData, isLoading } = useQuery({
    queryKey: ['comparison', selectedPlayers.map(p => p.id), season],
    queryFn: () => apiClient.comparePlayers(selectedPlayers.map(p => p.id), season),
    enabled: selectedPlayers.length >= 2,
  });

  const handleAddPlayer = (player: Player) => {
    if (selectedPlayers.length >= 6) {
      alert('Maximum 6 players allowed');
      return;
    }
    if (selectedPlayers.find(p => p.id === player.id)) {
      alert('Player already selected');
      return;
    }
    const newPlayers = [...selectedPlayers, player];
    setSelectedPlayers(newPlayers);
    updateURL(newPlayers);
    setShowPlayerSearch(false);
  };

  const handleRemovePlayer = (playerId: number) => {
    const newPlayers = selectedPlayers.filter(p => p.id !== playerId);
    setSelectedPlayers(newPlayers);
    updateURL(newPlayers);
  };

  const updateURL = (players: Player[]) => {
    const ids = players.map(p => p.id).join(',');
    if (ids) {
      router.push(`/compare?players=${ids}&season=${season}`);
    } else {
      router.push('/compare');
    }
  };

  const handleShare = () => {
    const url = window.location.href;
    navigator.clipboard.writeText(url);
    alert('Comparison link copied to clipboard!');
  };

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Player Comparison
          </h1>
          <p className="text-gray-600">
            Compare up to 6 players side-by-side with advanced metrics
          </p>
        </div>

        {/* Player Selection */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Selected Players ({selectedPlayers.length}/6)</h2>
            <div className="flex items-center space-x-3">
              <select
                value={season}
                onChange={(e) => setSeason(Number(e.target.value))}
                className="px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#FE5000]"
              >
                {[2024, 2023, 2022].map((yr) => (
                  <option key={yr} value={yr}>{yr} Season</option>
                ))}
              </select>
              {selectedPlayers.length >= 2 && (
                <button
                  onClick={handleShare}
                  className="inline-flex items-center px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-md transition-colors"
                >
                  <Share2 className="h-4 w-4 mr-2" />
                  Share
                </button>
              )}
            </div>
          </div>

          {/* Selected Players Grid */}
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-4">
            {selectedPlayers.map((player) => (
              <div key={player.id} className="relative bg-gray-50 rounded-lg p-4 border-2 border-gray-200">
                <button
                  onClick={() => handleRemovePlayer(player.id)}
                  className="absolute -top-2 -right-2 h-6 w-6 bg-red-500 hover:bg-red-600 text-white rounded-full flex items-center justify-center"
                >
                  <X className="h-4 w-4" />
                </button>
                <div className="h-16 w-16 mx-auto mb-2 rounded-full bg-gradient-to-br from-[#FE5000] to-[#FF7633] flex items-center justify-center text-white font-bold text-lg">
                  {player.name.split(' ').map(n => n[0]).join('')}
                </div>
                <div className="text-center">
                  <div className="font-semibold text-sm text-gray-900 truncate">{player.name}</div>
                  <div className="text-xs text-gray-500">{player.team_abbreviation}</div>
                </div>
              </div>
            ))}
            
            {/* Add Player Button */}
            {selectedPlayers.length < 6 && (
              <button
                onClick={() => setShowPlayerSearch(!showPlayerSearch)}
                className="bg-gray-50 hover:bg-gray-100 rounded-lg p-4 border-2 border-dashed border-gray-300 flex flex-col items-center justify-center transition-colors"
              >
                <Plus className="h-8 w-8 text-gray-400 mb-2" />
                <span className="text-sm text-gray-600">Add Player</span>
              </button>
            )}
          </div>

          {/* Player Search Dropdown */}
          {showPlayerSearch && (
            <div className="mt-4 p-4 bg-gray-50 rounded-lg">
              <PlayerSearch onSelect={handleAddPlayer} onClose={() => setShowPlayerSearch(false)} />
            </div>
          )}
        </div>

        {/* Comparison Content */}
        {selectedPlayers.length >= 2 ? (
          <div className="bg-white rounded-lg shadow-md p-6">
            {/* Category Tabs */}
            <div className="border-b border-gray-200 mb-6">
              <div className="flex space-x-8 overflow-x-auto">
                {statCategories.map((category) => (
                  <button
                    key={category.id}
                    onClick={() => setActiveCategory(category.id)}
                    className={`pb-4 px-1 text-sm font-medium whitespace-nowrap ${
                      activeCategory === category.id
                        ? 'border-b-2 border-[#FE5000] text-[#FE5000]'
                        : 'text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    {category.name}
                  </button>
                ))}
              </div>
            </div>

            {/* Stats Table */}
            {isLoading ? (
              <div className="text-center py-12">
                <div className="shimmer h-64 rounded-lg"></div>
              </div>
            ) : comparisonData ? (
              <div className="overflow-x-auto">
                <table className="min-w-full">
                  <thead>
                    <tr>
                      <th className="text-left py-3 px-4 font-semibold text-gray-700 bg-gray-50">Stat</th>
                      {selectedPlayers.map((player) => (
                        <th key={player.id} className="text-center py-3 px-4 font-semibold text-gray-700 bg-gray-50">
                          {player.name.split(' ')[1] || player.name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {statCategories.find(c => c.id === activeCategory)?.stats.map((stat) => (
                      <tr key={stat} className="border-t border-gray-200">
                        <td className="py-3 px-4 font-medium text-gray-900 capitalize">
                          {stat.replace(/_/g, ' ')}
                        </td>
                        {comparisonData.stats.map((playerStats) => {
                          const value = (playerStats.stats as any)[stat];
                          return (
                            <td key={playerStats.player_id} className="py-3 px-4 text-center font-mono font-semibold text-gray-900">
                              {value != null ? typeof value === 'number' ? value.toFixed(1) : value : 'N/A'}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-12 text-gray-500">
                Select at least 2 players to compare
              </div>
            )}
          </div>
        ) : (
          <div className="bg-white rounded-lg shadow-md p-12 text-center">
            <div className="h-16 w-16 mx-auto mb-4 rounded-full bg-[#FE5000]/10 flex items-center justify-center">
              <Plus className="h-8 w-8 text-[#FE5000]" />
            </div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">
              Select Players to Compare
            </h3>
            <p className="text-gray-600 mb-6">
              Add at least 2 players to start comparing their stats
            </p>
            <button
              onClick={() => setShowPlayerSearch(true)}
              className="inline-flex items-center px-6 py-3 bg-[#FE5000] hover:bg-[#CC4000] text-white font-semibold rounded-lg transition-colors"
            >
              <Plus className="h-5 w-5 mr-2" />
              Add First Player
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-gray-50 py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="shimmer h-64 rounded-lg"></div>
        </div>
      </div>
    }>
      <ComparePageContent />
    </Suspense>
  );
}
