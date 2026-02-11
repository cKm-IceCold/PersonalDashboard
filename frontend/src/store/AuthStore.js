import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';

/**
 * useAuthStore - A Zustand store for managing authentication state.
 * It uses the 'persist' middleware to save the state in localStorage.
 */
export const useAuthStore = create(
    persist(
        (set, get) => ({
            // --- State ---
            user: null,          // Stores user details (e.g., id, email)
            accessToken: null,   // Stores the JWT access token
            isLoading: false,    // Tracks if an auth operation is in progress
            error: null,         // Stores any auth-related error messages

            // --- Computed State / Getters ---
            // Returns true if there is a valid access token
            isAuthenticated: () => !!get().accessToken,

            // --- Actions ---

            /**
             * login: Updates the store with user data and the access token.
             * @param {Object} payload - Object containing 'user' and 'accessToken'
             */
            login: ({ user, accessToken }) =>
                set({
                    user,
                    accessToken,
                    error: null,
                }),

            /**
             * logout: Resets the auth state to null/initial values.
             */
            logout: () =>
                set({
                    user: null,
                    accessToken: null,
                    error: null,
                }),
        }),
        {
            // Configuration for persistence
            name: 'auth-storage', // Key name in localStorage
            storage: createJSONStorage(() => localStorage), // Use browser's localStorage

            /**
             * partialize: Filters which parts of the state are actually saved to storage.
             * We only want to persist 'user' and 'accessToken', not 'isLoading' or 'error'.
             */
            partialize: (state) => ({
                user: state.user,
                accessToken: state.accessToken,
            }),
        }
    )
);
