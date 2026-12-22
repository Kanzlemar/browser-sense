// What is that node process waiting for?
(async () => {
  const list = await (await fetch('http://127.0.0.1:9229/json')).json();
  const ws = new WebSocket(list[0].webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  const code = `JSON.stringify({resources: process.getActiveResourcesInfo(), argv: process.argv.slice(1).map(a => a.slice(-120)), handles: process._getActiveHandles().map(h => ({type: h.constructor.name, path: h.path || h._pipeName, destroyed: h.destroyed, connecting: h.connecting, readable: h.readable, writable: h.writable, readyState: h.readyState, pid: h.pid, exit: h.exitCode}))})`;
  ws.onmessage = m => { console.log('WHERE', JSON.parse(m.data).result?.result?.value); process.exit(0); };
  ws.send(JSON.stringify({id: 1, method: 'Runtime.evaluate', params: {expression: code}}));
  setTimeout(() => process.exit(1), 4000);
})().catch(e => { console.log('WHERE failed', String(e)); process.exit(1); });
