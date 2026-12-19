# Stage 1: shared counter

Build and start (from this directory):

    docker build -t toy-counter . && docker run --rm -p 8080:8080 toy-counter

The service listens on `0.0.0.0:$PORT` (default 8080). Counter starts at 0, memory only.

| Request | Response |
| --- | --- |
| `GET /health` | `200 {"status":"ok"}` |
| `GET /counter` | `200 {"value":N}` |
| `POST /counter/increment` | `200 {"value":N+1}` (body ignored) |
| `POST /_test/reset` with `{"value":7}` | `204`, empty body |
