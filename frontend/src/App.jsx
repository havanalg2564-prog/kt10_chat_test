import { useEffect, useRef, useState } from "react";

const WS_URL = "ws://localhost:8000/ws";

function Login({ onJoin }) {
    const [name, setName] = useState("");
    const submit = (e) => {
        e.preventDefault();
        if (name.trim()) onJoin(name.trim());
    };
    return (
        <form className="box" onSubmit={submit}>
            <h2>Вход в чат</h2>
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Ваше имя" autoFocus />
            <button>Войти</button>
        </form>
    );
}

function Chat({ username, onLeave }) {
    const [messages, setMessages] = useState([]);
    const [text, setText] = useState("");
    const wsRef = useRef(null);
    const endRef = useRef(null);

    useEffect(() => {
        const ws = new WebSocket(`${WS_URL}/${encodeURIComponent(username)}`);
        wsRef.current = ws;
        ws.onmessage = (e) => setMessages((prev) => [...prev, JSON.parse(e.data)]);
        ws.onclose = () => setMessages((prev) => [...prev, { type: "system", text: "Соединение закрыто", timestamp: new Date().toDateString() }]);
        return () => ws.close();
    }, [username]);

    useEffect(() => {
        endRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages]);

    const send = (e) => {
        e.preventDefault();
        const ws = wsRef.current;
        if (!text.trim() || !ws || ws.readyState !== WebSocket.OPEN) return;
        ws.send(JSON.stringify({ text }));
        setText("");
    };

    return (
        <div className="chat box">
            <div className="header">
                <b>Вы: {username}</b>
                <button onClick={onLeave}>Выйти</button>
            </div>

            <div className="messages">
                {messages.map((m, i) =>
                    m.type === "system" ? (
                        <div key={i} className="msg system">{m.text}</div>
                    ) : (
                        <div key={i} className={"msg" + (m.username === username ? " own " : "")}>
                            <b>{m.username}</b> <small>{new Date(m.timestamp).toLocaleDateString()}</small>
                            <div>{m.text}</div>
                        </div>
                    )
                )}
                <div ref={endRef} />
            </div>

            <form className="send" onSubmit={send}>
                <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Сообщение..." />
                <button>Отправить</button>
            </form>
        </div>
    )
}

export default function App() {
    const [username, setUsername] = useState(null);
    return username ? <Chat username={username} onLeave={() => setUsername(null)} /> : <Login onJoin={setUsername} />;
}