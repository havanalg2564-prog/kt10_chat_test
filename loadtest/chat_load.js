import ws from 'k6/ws';
import { check } from 'k6';
import { Trend, Counter } from 'k6/metrics';

const msgLatency = new Trend('msg_latency', true);
const msgSent = new Counter('msg_sent');
const msgEchoed = new Counter('msg_echoed');
const wsErrors = new Counter('ws_errors');

const USERS = parseInt(__ENV.USERS || '80', 10);

export const options = {
  scenarios: {
    chat_load: {
      executor: 'per-vu-iterations',
      vus: USERS,
      iterations: 1,
      maxDuration: '90s',
    },
  },
  thresholds: {
    msg_latency: ['p(95)<500'],
    ws_errors: ['count==0'],
  },
};

export default function () {
  const username = `loaduser_${__VU}_${Date.now()}`;
  const url = `ws://localhost:8000/ws/${username}`;

  const res = ws.connect(url, {}, function (socket) {
    socket.on('open', () => {
      socket.setInterval(() => {
        const timedPayload = JSON.stringify({
          text: `${Date.now()}|Тестовое сообщение от ${username}`,
        });

        socket.send(timedPayload);
        msgSent.add(1);
      }, 1000);

      socket.setTimeout(() => {
        socket.close();
      }, 60000);
    });

    socket.on('message', (data) => {
      try {
        const msg = JSON.parse(data);

        if (msg.type === 'message' && msg.username === username) {
          msgEchoed.add(1);

          const parts = msg.text.split('|');
          if (parts.length > 1) {
            const sentTime = parseInt(parts[0], 10);
            if (!isNaN(sentTime)) {
              msgLatency.add(Date.now() - sentTime);
            }
          }
        }
      } catch (e) {
        wsErrors.add(1);
      }
    });

    socket.on('error', (e) => {
      if (e.error() !== 'websocket: close sent') {
        wsErrors.add(1);
      }
    });
  });

  const connected = check(res, { 'status is 101': (r) => r && r.status === 101 });
  if (!connected) {
    wsErrors.add(1);
  }
}
