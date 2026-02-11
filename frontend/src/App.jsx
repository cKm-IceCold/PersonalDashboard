import React, { useEffect } from 'react';
import { useAuthStore } from './stores/authStore';
import Dashboard from './Dashboard';
import LoginForm from './components/LoginForm';

function App() {
  const checkAuth = useAuthStore((state) => state.checkAuth);
  const user = useAuthStore((state) => state.user);
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

  useEffect(() => {
    checkAuth(); // verify token on app load
  }, []);

  return isAuthenticated ? <Dashboard /> : <LoginForm />;
}

export default App;
