"""
server.py  —  Replay Floor Map Backend
WHAT THIS FILE DOES:
    1. Runs a web server on port 5000
    2. Serves the map webpage (public/index.html) to browsers
    3. Receives BLE scan data from our system at POST /stream
    4. Pushes live updates to any open browser tabs in real time

HOW TO RUN:
  source venv/bin/activate
  python server.py

HOW TO TEST:
  curl -X POST http://localhost:5000/stream \
       -H "Content-Type: application/json" \
       -d '[{"mac":"AA:BB:CC:DD:EE:FF","rssi":-65,"reader_id":"table-1"}]'
"""

from flask import Flask, request, jsonify, Response, stream_with_context
import json, socket, queue, threading

app = Flask(__name__, static_folder='public', static_url_path='')

latest_badges = []
client_queues = []
client_queues_lock = threading.Lock()

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/events')
def events():
    q = queue.Queue()
    with client_queues_lock:
        client_queues.append(q)
    print(f'[sse] browser connected — {len(client_queues)} client(s)')
    q.put(latest_badges)

    def generate():
        try:
            while True:
                badges = q.get(timeout=30)
                data = json.dumps({'type': 'badges', 'data': badges})
                yield f'data: {data}\n\n'
        except queue.Empty:
            yield ': keepalive\n\n'
        except GeneratorExit:
            pass
        finally:
            with client_queues_lock:
                if q in client_queues:
                    client_queues.remove(q)
            print(f'[sse] browser disconnected — {len(client_queues)} client(s)')

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
            'Access-Control-Allow-Origin': '*'
        }
    )

@app.route('/stream', methods=['POST'])
def stream():
    global latest_badges
    data = request.get_json()
    if data is None:
        return jsonify({'error': 'No JSON received'}), 400

    readings = data if isinstance(data, list) else [data]
    print(f'[stream] {len(readings)} reading(s) received')

    by_mac = {}
    for r in readings:
        mac       = r.get('mac')
        rssi      = r.get('rssi', -999)
        reader_id = r.get('reader_id')
        if not mac:
            continue
        if mac not in by_mac or rssi > by_mac[mac]['rssi']:
            by_mac[mac] = {'rssi': rssi, 'reader_id': reader_id}

    for mac, v in by_mac.items():
        new_badge = {
            'id':        mac,
            'reader_id': v['reader_id'],
            'rssi':      v['rssi'],
            'label':     mac[-4:]
        }
        idx = next((i for i, b in enumerate(latest_badges) if b['id'] == mac), -1)
        if idx >= 0:
            latest_badges[idx] = new_badge
        else:
            latest_badges.append(new_badge)

    broadcast(latest_badges)
    return jsonify({'ok': True, 'badges': len(latest_badges)})

@app.route('/badges', methods=['DELETE'])
def clear():
    global latest_badges
    latest_badges = []
    broadcast([])
    print('[badges] cleared')
    return jsonify({'ok': True})

def broadcast(badges):
    with client_queues_lock:
        for q in client_queues:
            q.put(badges)

if __name__ == '__main__':
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = '127.0.0.1'

    PORT = 5000
    print(f'\n✅  Replay Map →  http://localhost:{PORT}')
    print(f'    On network:     http://{local_ip}:{PORT}')
    print(f'\n👉  Give Alex:     http://{local_ip}:{PORT}/stream\n')

    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False, threaded=True)
