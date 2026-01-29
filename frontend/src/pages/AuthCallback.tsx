import React, { useEffect, useState, useRef } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { auth } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const AuthCallback: React.FC = () => {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const { login } = useAuth();
    const [error, setError] = useState<string | null>(null);
    const hasProcessedRef = useRef(false);

    useEffect(() => {
        // Prevent duplicate calls in StrictMode
        if (hasProcessedRef.current) {
            console.log('[AuthCallback] Already processed, skipping');
            return;
        }

        const code = searchParams.get('code');
        if (code) {
            hasProcessedRef.current = true;
            console.log('[AuthCallback] Processing auth code');

            auth.handleCallback(code)
                .then((response) => {
                    login(response.data);
                    navigate('/dashboard');
                })
                .catch((err) => {
                    console.error('Auth failed', err);
                    setError('Authentication failed. Please try again.');
                    hasProcessedRef.current = false; // Reset on error to allow retry
                });
        } else {
            setError('No authorization code found.');
        }
    }, [searchParams, navigate, login]);

    return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
            <div className="text-center">
                {error ? (
                    <div className="text-red-600">{error}</div>
                ) : (
                    <div className="flex flex-col items-center">
                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mb-4"></div>
                        <div className="text-gray-600">Authenticating...</div>
                    </div>
                )}
            </div>
        </div>
    );
};
