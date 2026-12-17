import React, { useEffect, useRef, useState } from 'react';

const LABELS = { me: 'You', bot: 'Support', admin: 'Administrator' };

function Notifications({ token, role }) {
    const isAdmin = role === 'ADMIN';
    const [status, setStatus] = useState('connecting');
    const [items, setItems] = useState([]);
    const [threads, setThreads] = useState({}); // client: {me: [...]}, admin: {userId: [...]}
    const [names, setNames] = useState({});
    const [selected, setSelected] = useState(null); // admin: open conversation
    const [target, setTarget] = useState('bot'); // client: 'bot' or 'admin'
    const [chatOpen, setChatOpen] = useState(false);
    const [draft, setDraft] = useState('');
    const socketRef = useRef(null);

    const addMessage = (key, message) =>
        setThreads((prev) => ({ ...prev, [key]: [...(prev[key] || []), message] }));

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
                    const key = data.from_user_id || 'me';
                    if (data.from_user_id) {
                        setNames((prev) => ({ ...prev, [key]: data.from_username || key.slice(0, 8) }));
                        setSelected((current) => current || key);
                    }
                    addMessage(key, { from: data.sender, text: data.message });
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

    const activeKey = isAdmin ? selected : 'me';

    const sendChat = (e) => {
        e.preventDefault();
        const text = draft.trim();
        const socket = socketRef.current;
        if (!text || !activeKey || !socket || socket.readyState !== WebSocket.OPEN) return;
        const message = isAdmin ? { type: 'chat', text, to_user_id: selected } : { type: 'chat', text, target };
        socket.send(JSON.stringify(message));
        addMessage(activeKey, { from: 'me', text });
        setDraft('');
    };

    const label = (from) => (from === 'user' ? names[activeKey] || 'User' : LABELS[from]);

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
            <div style={{ position: 'fixed', left: 16, bottom: 16, width: 320 }}>
                {chatOpen && (
                    <div style={{ background: '#fff', border: '1px solid #999', marginBottom: 8 }}>
                        <div style={{ padding: 6, borderBottom: '1px solid #999' }}>
                            {isAdmin ? (
                                Object.keys(threads).length === 0 ? <small>No conversations yet.</small> :
                                Object.keys(threads).map((key) => (
                                    <button key={key} onClick={() => setSelected(key)}
                                            style={{ fontWeight: key === selected ? 'bold' : 'normal' }}>
                                        {names[key] || key.slice(0, 8)}
                                    </button>
                                ))
                            ) : (
                                ['bot', 'admin'].map((t) => (
                                    <button key={t} onClick={() => setTarget(t)}
                                            style={{ fontWeight: t === target ? 'bold' : 'normal' }}>
                                        {t === 'bot' ? 'Assistant' : 'Administrator'}
                                    </button>
                                ))
                            )}
                        </div>
                        <div style={{ height: 240, overflowY: 'auto', padding: 8 }}>
                            {!isAdmin && target === 'admin' && (
                                <small>Administrators reply only while they are online.</small>
                            )}
                            {(threads[activeKey] || []).map((m, i) => (
                                <p key={i} style={{ textAlign: m.from === 'me' ? 'right' : 'left', margin: '6px 0' }}>
                                    <b>{label(m.from)}:</b> {m.text}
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
                <button onClick={() => setChatOpen(!chatOpen)}>{chatOpen ? 'Close chat' : 'Chat'}</button>
            </div>
        </div>
    );
}

export default Notifications;
