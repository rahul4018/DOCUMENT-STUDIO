# Scalability

- Stateless Django design intended (DB + storage + Redis).
- Local storage under `storage/` is node-local — replace with shared object storage for multi-instance.
- Celery workers scale independently when Redis broker is available.
- Circuit breakers / multi-instance load tests: not yet executed.
