import React, { useEffect, useRef, useState } from 'react';

function Notifications({ token, role }) {
    const [status, setStatus] = useState('connecting');
    const [items, setItems] = useState([]);
    const [chat, setChat] = useState([]);
    const [chatOpen, setChatOpen] = useState(false);
    const [draft, setDraft] = useState('');
    const socketRef = useRef(null);

    useEffect(() => {
        let socket;
        let retryTimer;
        let delay = 1000;
        let stopped = false;

        const connect = () => {
            const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
            socket = new WebSocket(`${scheme}://${window.location.host}/api/ws`);
            socketRef.current = socket;
            socket.onopen = () => socket.send(JSON.stringify({ token }));
            socket.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === 'connected') {
                    delay = 1000;
                    setStatus('connected');
                } else if (data.type === 'chat') {
                    setChat((prev) => [...prev, { from: data.sender || 'bot', text: data.message }]);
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

    const sendChat = (e) => {
        e.preventDefault();
        const text = draft.trim();
        const socket = socketRef.current;
        if (!text || !socket || socket.readyState !== WebSocket.OPEN) return;
        socket.send(JSON.stringify({ type: 'chat', text }));
        setChat((prev) => [...prev, { from: 'me', text }]);
        setDraft('');
    };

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
            {role === 'CLIENT' && (
                <div style={{ position: 'fixed', left: 16, bottom: 16, width: 300 }}>
                    {chatOpen && (
                        <div style={{ background: '#fff', border: '1px solid #999', marginBottom: 8 }}>
                            <div style={{ height: 240, overflowY: 'auto', padding: 8 }}>
                                {chat.length === 0 && <small>Ask me about your devices or consumption.</small>}
                                {chat.map((m, i) => (
                                    <p key={i} style={{ textAlign: m.from === 'me' ? 'right' : 'left', margin: '6px 0' }}>
                                        <b>{m.from === 'me' ? 'You' : 'Support'}:</b> {m.text}
                                    </p>
                                ))}
                            </div>
                            <form onSubmit={sendChat} style={{ display: 'flex', borderTop: '1px solid #999' }}>
                                <input value={draft} onChange={(e) => setDraft(e.target.value)}
                                       maxLength={500} placeholder="Type a message" style={{ flex: 1 }} />
                                <button type="submit">Send</button>
                            </form>
                        </div>
                    )}
                    <button onClick={() => setChatOpen(!chatOpen)}>{chatOpen ? 'Close chat' : 'Support chat'}</button>
                </div>
            )}
        </div>
    );
}

export default Notifications;
