# apimocker

Spin up mock REST APIs from a JSON config. Zero dependencies.

## Usage

```bash
# Generate sample config
python3 apimocker.py init routes.json

# Start mock server
python3 apimocker.py serve routes.json --port 8080
```

## Route Config

```json
{
  "routes": [
    {"method": "GET", "path": "/api/users", "status": 200, "body": [{"id": 1}]},
    {"method": "GET", "path": "/api/users/:id", "status": 200, "body": {"id": "{{id}}"}},
    {"method": "POST", "path": "/api/users", "status": 201, "body": {"created": true}},
    {"method": "GET", "path": "/api/slow", "status": 200, "body": {}, "delay": 2000}
  ]
}
```

## Features

- All HTTP methods (GET, POST, PUT, DELETE, PATCH)
- Path parameters (`:id` style)
- Custom status codes, headers, response bodies
- Simulated latency (`delay` in ms)
- Pattern matching with template interpolation

## Requirements

- Python 3.6+ (stdlib only)
