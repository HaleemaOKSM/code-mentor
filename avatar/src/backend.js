// WebSocket client for the mentor backend.

// Only show "tests passed" when this is true.
export function isVerifiedPass(r) {
  return Boolean(r && r.executed === true && r.sha256 && r.passed > 0 && r.failed === 0);
}

export function createMentorClient({
  url = `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`,
  onEvent,
  onConnection, // 'open' | 'closed' | 'lost'
  Socket = WebSocket,
  retryMs = 2000,
}) {
  let ws, timer, busy = false, stopped = false;

  function connect() {
    ws = new Socket(url);
    ws.onopen = () => onConnection?.('open');
    ws.onmessage = ({ data }) => {
      let event;
      try { event = JSON.parse(data); } catch { return; }
      if (event.type === 'status' && event.state === 'idle') busy = false;
      onEvent(event);
    };
    ws.onclose = () => {
      const wasBusy = busy;
      busy = false;
      onConnection?.(wasBusy ? 'lost' : 'closed');
      if (!stopped) timer = setTimeout(connect, retryMs);
    };
  }
  connect();

  return {
    submit(code, question, lang = 'fr') {
      if (busy || ws.readyState !== 1) return false;
      busy = true;
      ws.send(JSON.stringify({ type: 'submit', code, question, lang }));
      return true;
    },
    get busy() { return busy; },
    close() { stopped = true; clearTimeout(timer); ws.close(); },
  };
}