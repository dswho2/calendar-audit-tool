import React, { createContext, useContext, useState, useEffect, useRef } from 'react';
import { useAuth } from './AuthContext';

// ============================================================================
// Types
// ============================================================================

interface SSEEvent {
  type: string;
  data: any;
  timestamp: number;
}

interface SSEContextType {
  isConnected: boolean;
  isConnecting: boolean;
  lastEvent: SSEEvent | null;
}

// ============================================================================
// Context Creation
// ============================================================================

const SSEContext = createContext<SSEContextType | null>(null);

// ============================================================================
// Provider Component
// ============================================================================

export const SSEProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // State
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [lastEvent, setLastEvent] = useState<SSEEvent | null>(null);

  // Refs
  const eventSourceRef = useRef<EventSource | null>(null);

  // Auth context
  const { isAuthenticated, user } = useAuth();

  // ============================================================================
  // Connection Lifecycle
  // ============================================================================

  useEffect(() => {
    // Only create connection when authenticated AND user_id exists
    if (!isAuthenticated || !user?.user_id) {
      // Clean up existing connection if auth state changes
      if (eventSourceRef.current) {
        console.log('[SSEProvider] Closing connection - not authenticated or no user_id');
        eventSourceRef.current.close();
        eventSourceRef.current = null;
        setIsConnected(false);
        setIsConnecting(false);
        setLastEvent(null);
      }
      return;
    }

    // Prevent duplicate connections (important for StrictMode)
    if (eventSourceRef.current) {
      console.log('[SSEProvider] Connection already exists, skipping creation');
      return;
    }

    console.log('[SSEProvider] Creating SSE connection for user:', user.user_id);

    // Create EventSource
    const eventSource = new EventSource(
      `http://localhost:8000/api/updates/stream/?user_id=${user.user_id}`
    );

    eventSourceRef.current = eventSource;
    setIsConnecting(true);

    // Connection opened (but not necessarily ready)
    eventSource.onopen = () => {
      console.log('[SSEProvider] Connection opened, readyState:', eventSource.readyState);
    };

    // Server sends 'connected' event when ready
    eventSource.addEventListener('connected', (event) => {
      console.log('[SSEProvider] Received connected event:', event.data);
      setIsConnected(true);
      setIsConnecting(false);

      const sseEvent: SSEEvent = {
        type: 'connected',
        data: event.data,
        timestamp: Date.now()
      };
      setLastEvent(sseEvent);
    });

    // Calendar updated event
    eventSource.addEventListener('calendar_updated', (event) => {
      console.log('[SSEProvider] Received calendar_updated event:', event.data);

      const sseEvent: SSEEvent = {
        type: 'calendar_updated',
        data: event.data,
        timestamp: Date.now()
      };
      setLastEvent(sseEvent);
    });

    // Error handling
    eventSource.onerror = (error) => {
      console.error('[SSEProvider] Connection error, readyState:', eventSource.readyState);

      if (eventSource.readyState === EventSource.CONNECTING) {
        // Auto-reconnecting
        console.log('[SSEProvider] Connection lost, auto-reconnecting...');
        setIsConnected(false);
        setIsConnecting(true);
      } else if (eventSource.readyState === EventSource.CLOSED) {
        // Permanently closed
        console.error('[SSEProvider] Connection permanently closed');
        setIsConnected(false);
        setIsConnecting(false);
      }

      // Don't close - let EventSource handle reconnection
    };

    // Cleanup on unmount or dependency change
    return () => {
      console.log('[SSEProvider] Cleaning up SSE connection');
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
      }
      setIsConnected(false);
      setIsConnecting(false);
    };
  }, [isAuthenticated, user?.user_id]);

  // ============================================================================
  // Context Value
  // ============================================================================

  const value: SSEContextType = {
    isConnected,
    isConnecting,
    lastEvent,
  };

  return (
    <SSEContext.Provider value={value}>
      {children}
    </SSEContext.Provider>
  );
};

// ============================================================================
// Hook
// ============================================================================

export const useSSE = () => {
  const context = useContext(SSEContext);
  if (!context) {
    throw new Error('useSSE must be used within an SSEProvider');
  }
  return context;
};
