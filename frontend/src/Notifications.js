import React, { useEffect, useState } from 'react';

function Notifications({ token }) {
    const [status, setStatus] = useState('connecting');
    const [items, setItems] = useState([]);

    useEffect(() => {
        let socket;
        let retryTimer;
        let delay = 1000;
        let stopped = false;

        const connect = () => {
            const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
            socket = new WebSocket(`${scheme}://${window.location.host}/api/ws`);
            socket.onopen = () => socket.send(JSON.stringify({ token }));
            socket.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === 'connected') {
                    delay = 1000;
                    setStatus('connected');
                } else {
                    const item = { ...data, key: `${Date.now()}-${Math.random()}` };
                    setItems((prev) => [...prev, item].slice(-5));
                }
            };
            socket.onclose = (event) => {
                if (stopped) return;
                if (event.code === 4401) {
                    setStatus('off: please log in again');
                    return;
                }
                setStatus('reconnecting');
                retryTimer = setTimeout(connect, delay);
                delay = Math.min(delay * 2, 30000);
            };
        };

        connect();
        return () => {
            stopped = true;
            clearTimeout(retryTimer);
            socket.close();
        };
    }, [token]);

    const dismiss = (key) => setItems((prev) => prev.filter((i) => i.key !== key));

    return (
        <div aria-live="polite">
            <small style={{ padding: '0 10px' }}>Live updates: {status}</small>
            <div style={{ position: 'fixed', right: 16, bottom: 16, maxWidth: 320 }}>
                {items.map((item) => (
                    <div key={item.key} style={{ background: '#fff3cd', border: '1px solid #e0a800', padding: 10, marginTop: 8 }}>
                        {item.message}{' '}
                        <button onClick={() => dismiss(item.key)}>Dismiss</button>
                    </div>
                ))}
            </div>
        </div>
    );
}

export default Notifications;
