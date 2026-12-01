"""DocX 审单台 HTTP 入口：只做路由与响应，业务在 api / api_ext。"""
import json
import os
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

import api
import api_ext
import store

CT = {'pdf': 'application/pdf', 'png': 'image/png', 'jpg': 'image/jpeg',
      'jpeg': 'image/jpeg', 'webp': 'image/webp'}


class H(BaseHTTPRequestHandler):
    server_version = 'docx/2.0'

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(b)

    def _blob(self, name, data):
        ext = os.path.splitext(name)[1].lower().lstrip('.')
        self.send_response(200)
        self.send_header('Content-Type', CT.get(ext, 'application/octet-stream'))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return self.rfile.read(n) if n else b''

    def _json_body(self):
        try:
            return json.loads(self._body() or b'{}')
        except Exception:
            return {}

    def _parts(self):
        p = urlparse(self.path)
        return [unquote(x) for x in p.path.strip('/').split('/') if x], parse_qs(p.query)

    def do_GET(self):
        try:
            parts, q = self._parts()
            if parts == ['health']:
                return self._send(api.health())
            if parts == ['cases']:
                return self._send({'cases': store.list_cases()})
            if len(parts) == 2 and parts[0] == 'cases':
                c = store.load_case(parts[1])
                return self._send(c) if c else self._send({'error': 'not found'}, 404)
            if len(parts) == 4 and parts[0] == 'cases' and parts[2] == 'files':
                f, data = api.file_blob(parts[1], parts[3])
                return self._blob(f['name'], data) if f else self._send({'error': 'not found'}, 404)
            if parts == ['skills']:
                return self._send(api_ext.skills())
            if parts == ['settings']:
                return self._send(api_ext.settings())
            if parts == ['models']:
                return self._send(api_ext.models())
            if parts == ['audit']:
                return self._send(api_ext.audit((q.get('limit') or ['100'])[0]))
            self._send({'error': 'bad route'}, 404)
        except Exception as e:
            self._send({'error': str(e), 'trace': traceback.format_exc()[-600:]}, 500)

    def do_POST(self):
        try:
            parts, q = self._parts()
            if parts == ['cases']:
                return self._send(api.create(self._json_body()))
            if len(parts) == 3 and parts[0] == 'cases' and parts[2] == 'files':
                name = (q.get('name') or ['file'])[0]
                data = self._body()
                if not data:
                    return self._send({'error': 'empty'}, 400)
                it = api.add_file(parts[1], name, data)
                return self._send({'file': it}) if it else self._send({'error': 'not found'}, 404)
            if len(parts) == 3 and parts[0] == 'cases' and parts[2] == 'run':
                c = api.run(parts[1])
                return self._send(c) if c else self._send({'error': 'not found'}, 404)
            if len(parts) == 3 and parts[0] == 'cases' and parts[2] == 'config':
                c = store.load_case(parts[1])
                if not c:
                    return self._send({'error': 'not found'}, 404)
                c['config'] = {**(c.get('config') or {}), **self._json_body()}
                store.save_case(c)
                return self._send(c['config'])
            if len(parts) == 3 and parts[0] == 'cases' and parts[2] == 'adjudicate':
                r = api_ext.adjudicate(parts[1], self._json_body())
                return self._send(r) if r else self._send({'error': 'not found'}, 404)
            if len(parts) == 2 and parts[0] == 'skills':
                s = api_ext.set_skill(parts[1], self._json_body())
                return self._send(s) if s else self._send({'error': 'not found'}, 404)
            if parts == ['settings', 'rules']:
                return self._send(api_ext.set_rules(self._json_body()))
            if parts == ['settings', 'routing']:
                return self._send(api_ext.set_routing(self._json_body()))
            if parts == ['settings', 'harness']:
                return self._send(api_ext.set_harness(self._json_body()))
            if len(parts) == 2 and parts[0] == 'models':
                return self._send(api_ext.set_model(parts[1], self._json_body()))
            self._send({'error': 'bad route'}, 404)
        except Exception as e:
            self._send({'error': str(e), 'trace': traceback.format_exc()[-600:]}, 500)

    def do_DELETE(self):
        try:
            parts, q = self._parts()
            if len(parts) == 4 and parts[0] == 'cases' and parts[2] == 'files':
                c = api.del_file(parts[1], parts[3])
                return self._send(c) if c else self._send({'error': 'not found'}, 404)
            if len(parts) == 2 and parts[0] == 'cases':
                store.delete_case(parts[1])
                return self._send({'ok': True})
            self._send({'error': 'bad route'}, 404)
        except Exception as e:
            self._send({'error': str(e)}, 500)


def main():
    store.init()
    port = int(os.environ.get('DOCX_PORT', '8787'))
    host = os.environ.get('DOCX_HOST', '127.0.0.1')
    print('docx-api listening on %s:%d root=%s db=%s' % (host, port, store.ROOT, store.dbinfo()),
          flush=True)
    ThreadingHTTPServer((host, port), H).serve_forever()


if __name__ == '__main__':
    main()
