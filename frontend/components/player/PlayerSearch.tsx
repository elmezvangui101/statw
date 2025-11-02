'use client';

import { useState, useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { Search, X } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import apiClient from '@/lib/api';
import { Player } from '@/types';

interface PlayerSearchProps {
  onClose?: () => void;
  onSelect?: (player: Player) => void;
}

export default function PlayerSearch({ onClose, onSelect }: PlayerSearchProps) {
  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();

  // Debounce search query
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(query);
    }, 300);

    return () => clearTimeout(timer);
  }, [query]);

  // Search query
  const { data, isLoading } = useQuery({
    queryKey: ['search', debouncedQuery],
    queryFn: () => apiClient.search(debouncedQuery),
    enabled: debouncedQuery.length >= 2,
  });

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handlePlayerClick = (player: Player) => {
    if (onSelect) {
      onSelect(player);
    } else {
      router.push(`/players/${player.id}`);
    }
    onClose?.();
  };

  return (
    <div className="w-full max-w-2xl mx-auto">
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
        <input
          ref={inputRef}
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search for players..."
          className="w-full pl-10 pr-10 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#FE5000] focus:border-transparent"
        />
        {query && (
          <button
            onClick={() => setQuery('')}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {/* Results */}
      {debouncedQuery.length >= 2 && (
        <div className="mt-2 bg-white border border-gray-200 rounded-lg shadow-lg max-h-96 overflow-y-auto">
          {isLoading ? (
            <div className="p-4 text-center text-gray-500">Searching...</div>
          ) : data?.players && data.players.length > 0 ? (
            <div>
              <div className="px-4 py-2 bg-gray-50 border-b border-gray-200 text-xs font-semibold text-gray-600 uppercase">
                Players
              </div>
              {data.players.map((player) => (
                <button
                  key={player.id}
                  onClick={() => handlePlayerClick(player)}
                  className="w-full flex items-center space-x-3 px-4 py-3 hover:bg-gray-50 transition-colors border-b border-gray-100 last:border-0"
                >
                  <div className="h-10 w-10 rounded-full bg-gradient-to-br from-[#FE5000] to-[#FF7633] flex items-center justify-center text-white font-semibold">
                    {player.name.split(' ').map(n => n[0]).join('')}
                  </div>
                  <div className="flex-1 text-left">
                    <div className="font-medium text-gray-900">{player.name}</div>
                    <div className="text-sm text-gray-500">
                      {player.team_abbreviation} • {player.position}
                    </div>
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <div className="p-4 text-center text-gray-500">
              No players found
            </div>
          )}
        </div>
      )}

      {debouncedQuery.length > 0 && debouncedQuery.length < 2 && (
        <div className="mt-2 p-4 text-center text-sm text-gray-500">
          Type at least 2 characters to search
        </div>
      )}
    </div>
  );
}
