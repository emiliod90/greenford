// Play the world on this computer: npm run play, then open http://localhost:5173
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.cwd(), port = +(process.argv[2] || 5173), type = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.jpg': 'image/jpeg' };
http.createServer((q, r) => {
  const f = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html')); if (!f.startsWith(root)) return r.writeHead(403).end();
  fs.readFile(f, (e, d) => e ? r.writeHead(404).end('not found') : r.writeHead(200, { 'content-type': type[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }).end(d));
}).listen(port, '127.0.0.1', () => console.log(`Open http://localhost:${port}`));
