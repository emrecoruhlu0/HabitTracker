import http from 'k6/http';
import { check, sleep } from 'k6';
import { Trend } from 'k6/metrics';

export const options = {
  scenarios: {
    mixed: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 20 },
        { duration: '60s', target: 50 },
        { duration: '30s', target: 0 },
      ],
      gracefulRampDown: '10s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<300'],
  },
};

const BASE = __ENV.BASE_URL || 'http://localhost:8000';
const writeLatency = new Trend('write_latency_ms');

function randomDate() {
  const start = new Date(2026, 0, 1).getTime();
  const end = new Date(2026, 11, 31).getTime();
  const t = start + Math.random() * (end - start);
  return new Date(t).toISOString().slice(0, 10);
}

export default function () {
  // 70% read, 30% write
  if (Math.random() < 0.7) {
    const r = http.get(`${BASE}/entries`);
    check(r, { 'list 200': (res) => res.status === 200 });
  } else {
    const day = randomDate();
    const payload = JSON.stringify({
      sport: Math.random() < 0.5,
      creatine: Math.random() < 0.5,
    });
    const r = http.put(`${BASE}/entries/${day}`, payload, {
      headers: { 'Content-Type': 'application/json' },
    });
    writeLatency.add(r.timings.duration);
    check(r, { 'put 200': (res) => res.status === 200 });
  }
  sleep(0.1);
}
