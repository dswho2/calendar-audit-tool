import axios from 'axios';

const client = axios.create({
    baseURL: 'http://localhost:8000/api',
    headers: {
        'Content-Type': 'application/json',
    },
});

export const auth = {
    getGoogleUrl: () => client.get('/auth/google/url/'),
    handleCallback: (code: string) => client.post('/auth/google/callback/', { code }),
};

export const api = {
    getMetrics: (userId?: string) => client.get(`/metrics/${userId ? `?user_id=${userId}` : ''}`),
    syncCalendar: (userId?: string) => client.post('/calendar/sync/', { user_id: userId }),
    getFocusTimeMetrics: (userId?: string) => client.get(`/focus-time/${userId ? `?user_id=${userId}` : ''}`),
};

export default client;
