# Performance

Implemented:

- Server-side pagination (`StandardPagination`, max page size 100).
- Tools catalog caching (LocMem; Redis when `USE_REDIS_CACHE=true`).
- Job list uses `select_related("output_file")`.
- Heavy work via Celery tasks (eager locally).
- Frontend tool search is client-side filtered (no per-keystroke API).
- Skeleton loaders on tool grid.

Pending measurement: p95 latency dashboards, Brotli at reverse proxy, N+1 audits on future list endpoints, WebP asset pipeline.
