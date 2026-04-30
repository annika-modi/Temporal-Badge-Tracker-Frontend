# Replay Floor Map

Live BLE dot visualizer for Moscone South – Level 00.

## Setup (one time)

```bash
npm install
```

## Run

```bash
npm start
```

Then open **http://localhost:3000** in Chrome.

---

## How to send dots

### Option A — Push a full list (replaces all dots)

```bash
curl -X POST http://localhost:3000/stream \
     -H "Content-Type: application/json" \
     -d '[
       {"id":"t1","x":510,"y":620,"label":"Table 1","status":"available"},
       {"id":"t2","x":570,"y":620,"label":"Table 2","status":"occupied"},
       {"id":"t3","x":630,"y":620,"label":"Table 3","status":"reserved"}
     ]'
```

### Option B — Update/add a single dot (upsert by id)

```bash
curl -X POST http://localhost:3000/dot \
     -H "Content-Type: application/json" \
     -d '{"id":"badge-42","x":630,"y":680,"label":"Badge 42","status":"occupied"}'
```

### Option C — Clear all dots

```bash
curl -X DELETE http://localhost:3000/dots
```

---

## JSON format

| Field    | Type   | Required | Description                                      |
|----------|--------|----------|--------------------------------------------------|
| `id`     | string | ✅       | Unique identifier (used for upsert on `/dot`)    |
| `x`      | number | ✅       | Pixel X on the original map image                |
| `y`      | number | ✅       | Pixel Y on the original map image                |
| `label`  | string | —        | Text shown on hover                              |
| `status` | string | —        | `available` · `occupied` · `reserved` · anything |

**Finding coordinates:** Click anywhere on the map in the browser — the pixel coords appear as a tooltip and are copied to your clipboard.

---

## Status colors

| Status      | Color  |
|-------------|--------|
| available   | 🟢 green  |
| occupied    | 🔴 red    |
| reserved    | 🟠 orange |
| anything else | 🔵 blue |

---

## From your BLE backend

Call `POST /stream` with the current state whenever your BLE system updates:

```js
// Node.js example
const res = await fetch('http://localhost:3000/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(yourDotsArray)
});
```

```python
# Python example
import requests
requests.post('http://localhost:3000/stream', json=your_dots_list)
```
