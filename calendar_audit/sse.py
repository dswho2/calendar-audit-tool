"""
Server-Sent Events (SSE) implementation for real-time updates.
"""
import json
import time
from queue import Queue, Empty
from threading import Lock
from typing import Dict

# Simple in-memory pub/sub for SSE
# In production, use Redis pub/sub or similar
class SSEBroadcaster:
    def __init__(self):
        self.subscribers: Dict[str, Queue] = {}
        self.lock = Lock()

    def subscribe(self, user_id: str) -> Queue:
        """Subscribe to updates for a specific user"""
        queue = Queue(maxsize=10)
        with self.lock:
            self.subscribers[user_id] = queue
            print(f"[SSE] User {user_id} subscribed. Active subscribers: {list(self.subscribers.keys())}")
        return queue

    def unsubscribe(self, user_id: str):
        """Unsubscribe from updates"""
        with self.lock:
            if user_id in self.subscribers:
                del self.subscribers[user_id]

    def broadcast(self, user_id: str, event_type: str, data: dict):
        """Broadcast an event to a specific user"""
        with self.lock:
            print(f"[SSE] Broadcasting to user_id={user_id}, event={event_type}")
            print(f"[SSE] Active subscribers: {list(self.subscribers.keys())}")
            if user_id in self.subscribers:
                try:
                    self.subscribers[user_id].put({
                        'event': event_type,
                        'data': data
                    }, block=False)
                    print(f"[SSE] Successfully queued event for user {user_id}")
                except:
                    # Queue full, skip
                    print(f"[SSE] Queue full for user {user_id}, skipping")
            else:
                print(f"[SSE] WARNING: No subscriber found for user_id={user_id}")

# Global broadcaster instance
broadcaster = SSEBroadcaster()


def format_sse(data: dict, event: str = None) -> str:
    """Format data as SSE message"""
    msg = f"data: {json.dumps(data)}\n"
    if event:
        msg = f"event: {event}\n" + msg
    msg += "\n"
    return msg


def event_stream(user_id: str):
    """Generator that yields SSE events"""
    print(f"[SSE] Starting event stream for user_id={user_id}")
    queue = broadcaster.subscribe(user_id)

    # Send initial connection confirmation
    print(f"[SSE] Sending initial connection event")
    yield format_sse({'status': 'connected', 'user_id': user_id}, 'connected')
    print(f"[SSE] Initial event sent, entering main loop")

    try:
        # Send keepalive every 5 seconds to keep connection alive
        loop_count = 0
        while True:
            try:
                loop_count += 1
                # Only log every 60 iterations (5 minutes)
                if loop_count % 60 == 0:
                    print(f"[SSE] Connection alive for {loop_count * 5}s for user {user_id}")

                # Wait for event with timeout
                message = queue.get(timeout=5)
                print(f"[SSE] Got message for {user_id}: {message}")
                yield format_sse(message['data'], message['event'])
            except Empty:
                # Send keepalive comment every 5 seconds
                yield ": keepalive\n\n"
            except Exception as e:
                print(f"[SSE] Error in event stream for {user_id}: {e}")
                import traceback
                traceback.print_exc()
                # Continue the loop instead of breaking
                yield ": error\n\n"
    except GeneratorExit:
        print(f"[SSE] Client disconnected: user_id={user_id}")
    except Exception as e:
        print(f"[SSE] Unexpected error in generator: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print(f"[SSE] Unsubscribing user {user_id}")
        broadcaster.unsubscribe(user_id)
