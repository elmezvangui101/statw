'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';
import Link from 'next/link';
import apiClient from '@/lib/api';

const CURRENT_SEASON = 2024;

const statTypes = [
  { id: 'points', name: 'Points' },
  { id: 'rebounds', name: 'Rebounds' },
  { id: 'assists', name: 'Assists' },
  { id: 'steals', name: 'Steals' },
  { id: 'blocks', name: 'Blocks' },
];

const advancedMetrics = [
  { id: 'true_shooting', name: 'True Shooting %' },
  { id: 'per', name: 'Player Efficiency Rating' },
  { id: 'usage_rate', name: 'Usage Rate' },
  { id: 'bpm', name: 'Box Plus/Minus' },
];

export default function StatsPage() {
  const [season, setSeason] = useState(CURRENT_SEASON);
  const [activeTab, setActiveTab] = useState<'traditional' | 'advanced'>('traditional');
  const [selectedStat, setSelectedStat] = useState('points');

  // Fetch stat leaders
  const { data: leaders, isLoading } = useQuery({
    queryKey: ['stat-leaders', selectedStat, season],
    queryFn: () => apiClient.getStatLeaders(selectedStat, season, 50),
    enabled: activeTab === 'traditional',
  });

  // Fetch advanced metric leaders
  const { data: advancedLeaders, isLoading: advancedLoading } = useQuery({
    queryKey: ['advanced-leaders', season],
    queryFn: () => apiClient.getAdvancedMetricLeaders(season, 50),
    enabled: activeTab === 'advanced',
  });

  const currentLeaders = activeTab === 'traditional' ? leaders : advancedLeaders;
  const currentLoading = activeTab === 'traditional' ? isLoading : advancedLoading;

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            Stat Leaders
          </h1>
          <p className="text-gray-600">
            Top performers across traditional and advanced metrics
          </p>
        </div>

        {/* Controls */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between space-y-4 md:space-y-0">
            {/* Tab Switcher */}
            <div className="flex bg-gray-100 rounded-lg p-1">
              <button
                onClick={() => setActiveTab('traditional')}
                className={`px-4 py-2 rounded-md font-medium transition-colors ${
                  activeTab === 'traditional'
                    ? 'bg-white text-gray-900 shadow'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                Traditional
              </button>
              <button
                onClick={() => setActiveTab('advanced')}
                className={`px-4 py-2 rounded-md font-medium transition-colors ${
                  activeTab === 'advanced'
                    ? 'bg-white text-gray-900 shadow'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                Advanced
              </button>
            </div>

            {/* Season Selector */}
            <select
              value={season}
              onChange={(e) => setSeason(Number(e.target.value))}
              className="px-4 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#FE5000]"
            >
              {[2024, 2023, 2022].map((yr) => (
                <option key={yr} value={yr}>{yr} Season</option>
              ))}
            </select>
          </div>

          {/* Stat Type Selector */}
          {activeTab === 'traditional' && (
            <div className="mt-4 flex flex-wrap gap-2">
              {statTypes.map((stat) => (
                <button
                  key={stat.id}
                  onClick={() => setSelectedStat(stat.id)}
                  className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                    selectedStat === stat.id
                      ? 'bg-[#FE5000] text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {stat.name}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Leaders Table */}
        <div className="bg-white rounded-lg shadow-md overflow-hidden">
          {currentLoading ? (
            <div className="p-8">
              {[...Array(10)].map((_, i) => (
                <div key={i} className="shimmer h-16 rounded-lg mb-2"></div>
              ))}
            </div>
          ) : currentLeaders && currentLeaders.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Rank
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Player
                    </th>
                    <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Team
                    </th>
                    <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Games
                    </th>
                    <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Value
                    </th>
                    <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Trend
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {currentLeaders.map((leader, index) => (
                    <tr key={leader.player_id} className="hover:bg-gray-50 transition-colors">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          {index < 3 ? (
                            <div className={`h-8 w-8 rounded-full flex items-center justify-center font-bold text-white ${
                              index === 0 ? 'bg-gradient-to-br from-yellow-400 to-yellow-600' :
                              index === 1 ? 'bg-gradient-to-br from-gray-300 to-gray-500' :
                              'bg-gradient-to-br from-orange-400 to-orange-600'
                            }`}>
                              {index + 1}
                            </div>
                          ) : (
                            <div className="h-8 w-8 rounded-full flex items-center justify-center font-bold text-gray-600 bg-gray-100">
                              {index + 1}
                            </div>
                          )}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <div className="h-10 w-10 rounded-full bg-gradient-to-br from-[#FE5000] to-[#FF7633] flex items-center justify-center text-white font-semibold mr-3">
                            {leader.player_name.split(' ').map(n => n[0]).join('')}
                          </div>
                          <div>
                            <Link 
                              href={`/players/${leader.player_id}`}
                              className="font-medium text-gray-900 hover:text-[#FE5000]"
                            >
                              {leader.player_name}
                            </Link>
                            <div className="text-sm text-gray-500">{leader.position}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-center">
                        <span className="text-sm font-medium text-gray-900">
                          {leader.team_abbreviation}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-center">
                        <span className="text-sm text-gray-500">
                          {leader.games_played}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-center">
                        <span className="font-mono text-lg font-bold text-[#FE5000]">
                          {leader.stat_value.toFixed(1)}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-center">
                        {leader.trend && leader.trend.length > 0 ? (
                          <div className="flex items-center justify-center space-x-1">
                            {leader.trend[leader.trend.length - 1] > leader.trend[0] ? (
                              <TrendingUp className="h-4 w-4 text-green-500" />
                            ) : leader.trend[leader.trend.length - 1] < leader.trend[0] ? (
                              <TrendingDown className="h-4 w-4 text-red-500" />
                            ) : (
                              <Minus className="h-4 w-4 text-gray-400" />
                            )}
                          </div>
                        ) : (
                          <span className="text-gray-400">-</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-12 text-center text-gray-500">
              No data available for this selection
            </div>
          )}
        </div>

        {/* Info Box */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="font-semibold text-blue-900 mb-2">
            About These Stats
          </h3>
          <p className="text-sm text-blue-700">
            {activeTab === 'traditional' 
              ? 'Traditional stats show per-game averages for qualifying players (minimum games played). Rankings update daily during the season.'
              : 'Advanced metrics use proprietary formulas to evaluate overall player impact. These include efficiency ratings, usage rates, and plus/minus statistics.'
            }
          </p>
        </div>
      </div>
    </div>
  );
}
