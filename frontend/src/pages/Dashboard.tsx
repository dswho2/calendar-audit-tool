import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useSSE } from '../context/SSEContext';
import { api } from '../api/client';
import { ArrowPathIcon, CalendarIcon, ClockIcon, UserGroupIcon, BriefcaseIcon, LightBulbIcon } from '@heroicons/react/24/outline';

const MetricCard: React.FC<{ title: string; value: string | number; subtitle?: string; icon: any; color: string }> = ({ title, value, subtitle, icon: Icon, color }) => (
    <div className="bg-white overflow-hidden shadow rounded-lg border-l-4" style={{ borderColor: color }}>
        <div className="p-5">
            <div className="flex items-center">
                <div className="flex-shrink-0">
                    <Icon className="h-6 w-6 text-gray-400" aria-hidden="true" />
                </div>
                <div className="ml-5 w-0 flex-1">
                    <dl>
                        <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
                        <dd>
                            <div className="text-lg font-medium text-gray-900">{value}</div>
                            {subtitle && <div className="text-xs text-gray-400 mt-1">{subtitle}</div>}
                        </dd>
                    </dl>
                </div>
            </div>
        </div>
    </div>
);

export const Dashboard: React.FC = () => {
    const { user, logout } = useAuth();
    const { isConnected, lastEvent } = useSSE();
    const [loading, setLoading] = useState(true);
    const [syncing, setSyncing] = useState(false);
    const [metrics, setMetrics] = useState<any>(null);
    const [updating, setUpdating] = useState(false);
    const [showFocusTime, setShowFocusTime] = useState(false);
    const [focusTimeData, setFocusTimeData] = useState<any>(null);
    const [loadingFocusTime, setLoadingFocusTime] = useState(false);
    const [isMockMode, setIsMockMode] = useState(false);

    // Detect mock mode based on user email
    useEffect(() => {
        if (user?.email === 'demo.user@example.com') {
            setIsMockMode(true);
        }
    }, [user]);

    const fetchMetrics = async () => {
        try {
            const response = await api.getMetrics(user?.user_id);
            setMetrics(response.data);
            return response.data; // Return data for comparison
        } catch (error) {
            console.error('Failed to fetch metrics', error);
            return null;
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchMetrics();
    }, []);

    // React to calendar_updated events from SSE
    useEffect(() => {
        if (lastEvent?.type === 'calendar_updated') {
            console.log('[Dashboard] Calendar updated, polling for changes...');
            setUpdating(true);

            // Capture current metrics to detect changes
            const currentTotal = metrics?.monthly_summary?.reduce((acc: any, curr: any) => acc + curr.meetings, 0) || 0;
            let attempts = 0;
            const maxAttempts = 10; // Poll for up to 10 seconds
            let cancelled = false;

            const pollForChanges = async () => {
                if (cancelled) return;

                attempts++;
                console.log(`[Dashboard] Polling attempt ${attempts}/${maxAttempts}`);

                try {
                    const newMetrics = await fetchMetrics();
                    if (cancelled) return;

                    // Check if metrics have actually changed
                    const newTotal = newMetrics?.monthly_summary?.reduce((acc: any, curr: any) => acc + curr.meetings, 0) || 0;

                    if (newTotal !== currentTotal) {
                        console.log(`[Dashboard] Metrics changed! (${currentTotal} → ${newTotal})`);
                        setUpdating(false);
                    } else if (attempts >= maxAttempts) {
                        console.log('[Dashboard] Max polling attempts reached');
                        setUpdating(false);
                    } else {
                        // Metrics haven't changed yet, poll again in 1 second
                        console.log('[Dashboard] No change yet, polling again...');
                        setTimeout(pollForChanges, 1000);
                    }
                } catch (err) {
                    console.error('[Dashboard] Fetch failed:', err);
                    setUpdating(false);
                }
            };

            // Start polling immediately
            pollForChanges();

            return () => {
                cancelled = true;
            };
        }
    }, [lastEvent]); // Don't include metrics - we capture it at the start

    const handleSync = async () => {
        setSyncing(true);
        try {
            await api.syncCalendar(user?.user_id);
            await fetchMetrics();
        } catch (error) {
            console.error(error);
        } finally {
            setSyncing(false);
        }
    };

    const handleAnalyzeFocusTime = async () => {
        // Clear previous results and fetch fresh data
        setShowFocusTime(false);
        setFocusTimeData(null);
        setLoadingFocusTime(true);
        try {
            const response = await api.getFocusTimeMetrics(user?.user_id);
            setFocusTimeData(response.data);
            setShowFocusTime(true);
        } catch (error) {
            console.error('Failed to analyze focus time', error);
        } finally {
            setLoadingFocusTime(false);
        }
    };

    if (loading) return <div className="flex h-screen items-center justify-center">Loading...</div>;

    return (
        <div className="min-h-screen bg-gray-50">
            {/* Navigation */}
            <nav className="bg-white shadow">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex justify-between h-16">
                        <div className="flex">
                            <div className="flex-shrink-0 flex items-center">
                                <CalendarIcon className="h-8 w-8 text-indigo-600" />
                                <span className="ml-2 text-xl font-bold text-gray-800">Calendar Audit</span>
                            </div>
                        </div>
                        <div className="flex items-center">
                            <div className="mr-4 flex items-center gap-2">
                                <span className={`h-2 w-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-gray-400'}`} title={isConnected ? 'Live updates active' : 'Reconnecting...'}></span>
                                <span className="text-gray-500 text-sm">{user?.email}</span>
                                {updating && <span className="text-xs text-blue-600 animate-pulse">Updating...</span>}
                            </div>
                            <button onClick={logout} className="text-sm font-medium text-gray-500 hover:text-gray-700">
                                Sign out
                            </button>
                        </div>
                    </div>
                </div>
            </nav>

            {/* Mock Mode Banner */}
            {isMockMode && (
                <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4">
                    <div className="flex">
                        <div className="flex-shrink-0">
                            <svg className="h-5 w-5 text-yellow-400" viewBox="0 0 20 20" fill="currentColor">
                                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                            </svg>
                        </div>
                        <div className="ml-3">
                            <p className="text-sm text-yellow-700">
                                <strong>Demo Mode:</strong> You're viewing mock data. No Google account connected.
                            </p>
                        </div>
                    </div>
                </div>
            )}

            <main className="max-w-7xl mx-auto py-6 sm:px-6 lg:px-8">
                {/* Header Actions */}
                <div className="mb-8 flex justify-between items-center">
                    <h1 className="text-2xl font-semibold text-gray-900">Dashboard</h1>
                    <div className="flex gap-3">
                        <button
                            onClick={handleAnalyzeFocusTime}
                            disabled={loadingFocusTime}
                            className={`inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 ${loadingFocusTime ? 'opacity-50' : ''}`}
                        >
                            <LightBulbIcon className="h-4 w-4 mr-2" />
                            {loadingFocusTime ? 'Analyzing...' : 'Analyze Focus Time'}
                        </button>
                        <button
                            onClick={handleSync}
                            disabled={syncing}
                            className={`inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white ${syncing ? 'bg-indigo-400' : 'bg-indigo-600 hover:bg-indigo-700'}`}
                        >
                            <ArrowPathIcon className={`h-4 w-4 mr-2 ${syncing ? 'animate-spin' : ''}`} />
                            {syncing ? 'Syncing...' : 'Sync Calendar'}
                        </button>
                    </div>
                </div>

                {/* KPI Cards */}
                <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
                    <MetricCard
                        title="Avg Meetings/Week"
                        value={metrics?.weekly_averages?.avg_meetings || 0}
                        icon={UserGroupIcon}
                        color="#4F46E5"
                    />
                    <MetricCard
                        title="Avg Hours/Week"
                        value={metrics?.weekly_averages?.avg_hours || 0}
                        icon={ClockIcon}
                        color="#10B981"
                    />
                    <MetricCard
                        title="Recruiting Time"
                        value={`${metrics?.recruiting?.hours || 0} hrs`}
                        subtitle={`${metrics?.recruiting?.meetings || 0} meetings`}
                        icon={BriefcaseIcon}
                        color="#F59E0B"
                    />
                    <MetricCard
                        title="Total Tracked"
                        value={metrics?.monthly_summary?.reduce((acc: any, curr: any) => acc + curr.meetings, 0) || 0}
                        icon={CalendarIcon}
                        color="#EC4899"
                    />
                </div>

                {/* Focus Time Analysis Results */}
                {showFocusTime && focusTimeData && (
                    <div className="bg-blue-50 border-l-4 border-blue-400 p-6 mb-8 rounded-lg">
                        <div className="flex justify-between items-start mb-4">
                            <h3 className="text-lg font-medium text-blue-900">
                                Focus Time Analysis (Last 7 Work Days)
                            </h3>
                            <button
                                onClick={() => setShowFocusTime(false)}
                                className="text-blue-700 hover:text-blue-900 text-xl font-bold leading-none"
                            >
                                ✕
                            </button>
                        </div>

                        {/* Summary Stats */}
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
                            <div className="bg-white p-4 rounded-lg shadow-sm">
                                <div className="text-3xl font-bold text-indigo-600">
                                    {focusTimeData.summary?.focus_percentage}%
                                </div>
                                <div className="text-sm text-gray-600 mt-1">Focus Time</div>
                                <div className="text-xs text-gray-500 mt-1">
                                    {focusTimeData.summary?.total_focus_hours}h of uninterrupted work
                                </div>
                            </div>
                            <div className="bg-white p-4 rounded-lg shadow-sm">
                                <div className="text-3xl font-bold text-green-600">
                                    {focusTimeData.summary?.total_focus_hours}h
                                </div>
                                <div className="text-sm text-gray-600 mt-1">Total Focus Hours</div>
                                <div className="text-xs text-gray-500 mt-1">
                                    Across {focusTimeData.summary?.total_days_analyzed} work days
                                </div>
                            </div>
                            <div className="bg-white p-4 rounded-lg shadow-sm">
                                <div className="text-3xl font-bold text-orange-600">
                                    {focusTimeData.summary?.total_meeting_hours}h
                                </div>
                                <div className="text-sm text-gray-600 mt-1">Meeting Time</div>
                                <div className="text-xs text-gray-500 mt-1">
                                    Time spent in meetings
                                </div>
                            </div>
                        </div>

                        {/* Daily Breakdown */}
                        <div className="bg-white p-4 rounded-lg shadow-sm">
                            <h4 className="text-sm font-medium text-gray-700 mb-3">Daily Breakdown</h4>
                            <div className="space-y-2">
                                {focusTimeData.daily_breakdown?.map((day: any, idx: number) => {
                                    // Color code based on focus percentage
                                    const getPercentageColor = (pct: number) => {
                                        if (pct >= 50) return 'text-green-600';
                                        if (pct >= 25) return 'text-orange-600';
                                        return 'text-red-600';
                                    };

                                    return (
                                        <div key={idx} className="flex justify-between items-center py-2 border-b border-gray-100 last:border-0">
                                            <div className="flex-1">
                                                <span className="text-sm font-medium text-gray-800">{day.day_name}</span>
                                                <span className="text-xs text-gray-500 ml-2">({day.date})</span>
                                            </div>
                                            <div className="flex items-center gap-4">
                                                <div className="text-right">
                                                    <div className={`text-sm font-semibold ${getPercentageColor(day.focus_percentage)}`}>
                                                        {day.focus_percentage}%
                                                    </div>
                                                    <div className="text-xs text-gray-500">{Math.round(day.focus_minutes / 60 * 10) / 10}h focus</div>
                                                </div>
                                                <div className="text-right">
                                                    <div className="text-xs text-gray-600">{day.num_meetings} meetings</div>
                                                    <div className="text-xs text-gray-500">{Math.round(day.meeting_minutes / 60 * 10) / 10}h total</div>
                                                </div>
                                            </div>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Additional Stats */}
                        <div className="mt-4 text-xs text-gray-600 bg-white p-3 rounded">
                            <strong>About Focus Time:</strong> Focus time measures uninterrupted blocks of 60+ minutes without meetings during work hours (9 AM - 6 PM, excluding lunch).
                            Research shows that deep work requires at least 60 minutes of continuous time. Meeting time shows total hours spent in meetings across all analyzed days.
                        </div>
                    </div>
                )}

                {/* Main Content Grid */}
                <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                    {/* Monthly Trends */}
                    <div className="bg-white shadow rounded-lg p-6">
                        <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Monthly Trends</h3>
                        <div className="space-y-4">
                            {metrics?.monthly_summary?.length > 0 ? metrics.monthly_summary.map((month: any, idx: number) => (
                                <div key={idx}>
                                    <div className="flex justify-between text-sm font-medium text-gray-600 mb-1">
                                        <span>{month.month}</span>
                                        <span>{month.hours} hrs ({month.meetings} mtgs)</span>
                                    </div>
                                    <div className="w-full bg-gray-200 rounded-full h-2.5">
                                        <div
                                            className="bg-indigo-600 h-2.5 rounded-full"
                                            style={{ width: `${Math.min(100, (month.hours / 40) * 100)}%` }}
                                        ></div>
                                    </div>
                                </div>
                            )) : (
                                <p className="text-gray-500 italic">No data available. Use the Sync button.</p>
                            )}
                        </div>
                    </div>

                    {/* Top Attendees */}
                    <div className="bg-white shadow rounded-lg p-6">
                        <h3 className="text-lg leading-6 font-medium text-gray-900 mb-4">Top Collaborators</h3>
                        <div className="flow-root">
                            <ul className="-my-5 divide-y divide-gray-200">
                                {metrics?.top_attendees?.length > 0 ? metrics.top_attendees.map((person: any, idx: number) => (
                                    <li key={idx} className="py-4">
                                        <div className="flex items-center space-x-4">
                                            <div className="flex-shrink-0">
                                                <span className="inline-block h-8 w-8 rounded-full overflow-hidden bg-gray-100">
                                                    <svg className="h-full w-full text-gray-300" fill="currentColor" viewBox="0 0 24 24">
                                                        <path d="M24 20.993V24H0v-2.996A14.977 14.977 0 0112.004 15c4.904 0 9.26 2.354 11.996 5.993zM16.002 8.999a4 4 0 11-8 0 4 4 0 018 0z" />
                                                    </svg>
                                                </span>
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <p className="text-sm font-medium text-gray-900 truncate">
                                                    {person.email}
                                                </p>
                                            </div>
                                            <div>
                                                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                                                    {person.count} mtgs
                                                </span>
                                            </div>
                                        </div>
                                    </li>
                                )) : (
                                    <p className="text-gray-500 italic py-4">No collaborators found.</p>
                                )}
                            </ul>
                        </div>
                    </div>
                </div>
            </main>
        </div>
    );
};
