import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { Player } from '@/types';

interface ComparisonState {
  selectedPlayers: Player[];
  addPlayer: (player: Player) => void;
  removePlayer: (playerId: number) => void;
  clearPlayers: () => void;
  maxPlayers: number;
}

export const useComparisonStore = create<ComparisonState>()(
  persist(
    (set) => ({
      selectedPlayers: [],
      maxPlayers: 6,

      addPlayer: (player: Player) =>
        set((state) => {
          if (state.selectedPlayers.length >= state.maxPlayers) {
            return state;
          }
          if (state.selectedPlayers.some((p) => p.id === player.id)) {
            return state;
          }
          return {
            selectedPlayers: [...state.selectedPlayers, player],
          };
        }),

      removePlayer: (playerId: number) =>
        set((state) => ({
          selectedPlayers: state.selectedPlayers.filter((p) => p.id !== playerId),
        })),

      clearPlayers: () => set({ selectedPlayers: [] }),
    }),
    {
      name: 'comparison-storage',
    }
  )
);
