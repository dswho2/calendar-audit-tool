import React from 'react';
import { useNavigate } from 'react-router-dom';
import { auth } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const Login: React.FC = () => {
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleLogin = async () => {
        try {
            const response = await auth.getGoogleUrl();

            // Check if backend is in mock mode
            if (response.data.mock_mode) {
                // Auto-authenticate with mock user
                const mockUser = {
                    user_id: 'mock_user_123',
                    email: 'demo.user@example.com',
                    status: 'authenticated'
                };
                login(mockUser);
                navigate('/dashboard');
                return;
            }

            window.location.href = response.data.url;
        } catch (error) {
            console.error('Failed to get auth URL', error);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
            <div className="max-w-md w-full space-y-8">
                <div>
                    <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
                        Sign in to Calendar Audit
                    </h2>
                    <p className="mt-2 text-center text-sm text-gray-600">
                        Analyze your meeting habits and improve productivity
                    </p>
                </div>
                <div>
                    <button
                        onClick={handleLogin}
                        className="group relative w-full flex justify-center py-2 px-4 border border-transparent text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
                    >
                        Sign in with Google
                    </button>
                </div>
            </div>
        </div>
    );
};
