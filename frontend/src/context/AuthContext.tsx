import React, { createContext, useContext, useState, useEffect } from 'react';
import { User } from '../types';
import { endpoints } from '../api';

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
  role: string | null;
  isLoading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('coldguard_token'));
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('coldguard_token');
      if (storedToken) {
        try {
          const res = await endpoints.getMe();
          setUser(res.data);
          setToken(storedToken);
        } catch (error) {
          console.error('Failed to validate session token', error);
          localStorage.removeItem('coldguard_token');
          localStorage.removeItem('coldguard_user');
          setUser(null);
          setToken(null);
        }
      }
      setIsLoading(false);
    };

    initAuth();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await endpoints.login({ email, password });
    const { access_token, user_id, full_name, role } = res.data;
    localStorage.setItem('coldguard_token', access_token);
    const authUser: User = {
      id: user_id,
      email,
      full_name,
      role,
      created_at: new Date().toISOString()
    };
    localStorage.setItem('coldguard_user', JSON.stringify(authUser));
    setToken(access_token);
    setUser(authUser);
  };

  const logout = () => {
    localStorage.removeItem('coldguard_token');
    localStorage.removeItem('coldguard_user');
    setToken(null);
    setUser(null);
    window.location.href = '/login';
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        login,
        logout,
        isAuthenticated: !!token,
        role: user?.role || null,
        isLoading
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
