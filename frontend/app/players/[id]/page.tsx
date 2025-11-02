'use client';

import { use } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TrendingUp, BarChart3, Target } from 'lucide-react';
import Link from 'next/link';
import apiClient from '@/lib/api';

const CURRENT_SEASON = 2024;

export default function PlayerProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const playerId = parseInt(id);

  // Fetch player profile
  const { data: profile, isLoading } = useQuery({
    queryKey: ['player-profile', playerId, CURRENT_SEASON],
    queryFn: () => apiClient.getPlayerProfile(playerId, CURRENT_SEASON),
  });

  // Fetch game log
  const { data: gameLog } = useQuery({
    queryKey: ['player-gamelog', playerId, CURRENT_SEASON],
    queryFn: () => apiClient.getPlayerGameLog(playerId, CURRENT_SEASON, 15),
  });

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="shimmer h-64 rounded-lg mb-6"></div>
          <div className="grid md:grid-cols-2 gap-6">
            <div className="shimmer h-96 rounded-lg"></div>
            <div className="shimmer h-96 rounded-lg"></div>
          </div>
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="min-h-screen bg-gray-50 py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="bg-white rounded-lg shadow-md p-12 text-center">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Player Not Found</h2>
            <Link href="/" className="text-[#FE5000] hover:text-[#CC4000] font-semibold">
              Return Home
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const { player, current_season_stats } = profile;

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-md p-8 mb-6">
          <div className="flex flex-col md:flex-row items-center md:items-start space-y-4 md:space-y-0 md:space-x-6">
            <div className="h-32 w-32 rounded-full bg-gradient-to-br from-[#FE5000] to-[#FF7633] flex items-center justify-center text-white font-bold text-4xl">
              {player.name.split(' ').map(n => n[0]).join('')}
            </div>
            <div className="flex-1 text-center md:text-left">
              <h1 className="text-4xl font-bold text-gray-900 mb-2">
                {player.name}
              </h1>
              <div className="flex flex-wrap justify-center md:justify-start gap-4 text-gray-600 mb-4">
                <span>{player.team_name}</span>
                <span>•</span>
                <span>{player.position}</span>
                {player.jersey_number && (
                  <>
                    <span>•</span>
                    <span>#{player.jersey_number}</span>
                  </>
                )}
              </div>
              <div className="flex flex-wrap justify-center md:justify-start gap-3">
                <Link
                  href={`/compare?players=${playerId}`}
                  className="inline-flex items-center px-4 py-2 bg-[#FE5000] hover:bg-[#CC4000] text-white rounded-lg transition-colors"
                >
                  <BarChart3 className="h-4 w-4 mr-2" />
                  Compare
                </Link>
                <button className="inline-flex items-center px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors">
                  Add to Favorites
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Current Season Stats */}
        {current_season_stats && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <h2 className="text-2xl font-bold mb-6">
              {CURRENT_SEASON} Season Stats
            </h2>
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.points_per_game?.toFixed(1) || '0.0'}
                </div>
                <div className="text-sm text-gray-600 mt-1">PPG</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.rebounds_per_game?.toFixed(1) || '0.0'}
                </div>
                <div className="text-sm text-gray-600 mt-1">RPG</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.assists_per_game?.toFixed(1) || '0.0'}
                </div>
                <div className="text-sm text-gray-600 mt-1">APG</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.field_goal_percentage?.toFixed(1) || '0.0'}%
                </div>
                <div className="text-sm text-gray-600 mt-1">FG%</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.three_point_percentage?.toFixed(1) || '0.0'}%
                </div>
                <div className="text-sm text-gray-600 mt-1">3P%</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-mono font-bold text-[#FE5000]">
                  {current_season_stats.games_played || 0}
                </div>
                <div className="text-sm text-gray-600 mt-1">Games</div>
              </div>
            </div>
          </div>
        )}

        {/* Game Log */}
        {gameLog && gameLog.length > 0 && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-2xl font-bold mb-6">Recent Games</h2>
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Opponent</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Result</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">PTS</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">REB</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">AST</th>
                    <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">FG%</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {gameLog.map((game, index) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="px-4 py-3 text-sm text-gray-900">
                        {new Date(game.game_date).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3 text-sm text-gray-900">
                        {game.is_home ? 'vs' : '@'} {game.opponent}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`inline-flex items-center px-2 py-1 rounded text-xs font-semibold ${
                          game.result === 'W' 
                            ? 'bg-green-100 text-green-800' 
                            : 'bg-red-100 text-red-800'
                        }`}>
                          {game.result}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center font-mono text-gray-900">{game.points}</td>
                      <td className="px-4 py-3 text-center font-mono text-gray-900">{game.rebounds}</td>
                      <td className="px-4 py-3 text-center font-mono text-gray-900">{game.assists}</td>
                      <td className="px-4 py-3 text-center font-mono text-gray-900">
                        {game.field_goals_attempted > 0 
                          ? ((game.field_goals_made / game.field_goals_attempted) * 100).toFixed(1) 
                          : '0.0'}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
