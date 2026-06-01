# Legacy Java Compose deployment reference

This reference captures a concrete pattern from local Docker deployment of a split Java call-center app (`easycallcenter365` backend + `easycallcenter365-gui` admin UI + MySQL).

## Useful workflow

1. Create a clean deployment workspace with chosen backend and GUI sources.
2. Inspect all Maven roots:
   - backend root `pom.xml`
   - GUI root `pom.xml`
   - GUI runnable module such as `ruoyi-admin/pom.xml`
3. Write multi-stage Dockerfiles using Maven + JDK 8 build image and JRE 8 runtime image when the project targets Java 8.
4. Add `.dockerignore` with at least `target/`, `.git/`, `.mvn/`, and logs.
5. Compose services:
   - MySQL with an initialization SQL mounted into `/docker-entrypoint-initdb.d/`
   - backend service depending on MySQL health
   - admin GUI service depending on MySQL health
6. Patch active app configs so JDBC URLs use the Compose service name, e.g. `jdbc:mysql://mysql:3306/...` instead of `127.0.0.1`.
7. Set the intended Spring profile explicitly (`SPRING_PROFILES_ACTIVE=pro`) and verify the file selected by that profile.
8. Run `docker compose config`, then build/start.
9. Verify with:
   - `docker compose ps`
   - `docker logs --tail ...`
   - backend health endpoint, e.g. `/actuator/health`
   - admin login page with `curl -L`

## Issues seen and fixes

- Docker Hub pulls may fail or be very slow in CN network conditions. A practical workaround is pulling mirrored image names, tagging them back to canonical names, then building normally.
- Admin app had a source-code version vs SQL seed-data version guard. It aborted startup when `sys.version` did not match. For local deployability verification, changing the guard from fatal exception to warning allowed startup while keeping the mismatch visible.
- Backend telephony service assumed FreeSWITCH ESL at `127.0.0.1:8021` and performed a delayed `System.exit(1)` if unavailable. For local verification without FreeSWITCH, changing that fatal exit to a warning allowed the HTTP service to stay up.
- When reporting project progress for a legacy telephony Compose stack, actively verify the difference between “running containers” and “telephony business loop ready”: check `docker compose ps`, filtered `docker ps`, HTTP/login probes with `curl -L`, port probes for backend HTTP/admin/WebSocket/MySQL/FreeSWITCH/FunASR, and recent logs for repeated ESL connection failures. A Compose stack with backend+GUI+MySQL up but `8021` closed should be reported as locally deployable but not call-ready.
- For FreeSWITCH dependency diagnosis, do not assume a FreeSWITCH directory or vendor ZIP means the service is running. Verify with `pgrep -a freeswitch`, `ss -ltnp` for `8021`, and logs showing backend/GUI ESL connection success. Repeated `Connection refused: /172.17.0.1:8021` means the Java services are alive but telephony control is not connected.
- FreeSWITCH vendor/start scripts may contain stale install prefixes. If a script points at a missing path such as `/usr/local/freeswitchvideo/bin/freeswitch` while the unpacked runtime is under `/home/<user>/freeswitch`, check the actual binary and libraries before starting: `ldd /path/to/freeswitch/bin/freeswitch | grep 'not found'`. If `libfreeswitch.so.1` is present under the bundle's `lib/` but reported missing, fix the script or service environment to export `LD_LIBRARY_PATH=/path/to/freeswitch/lib` and use the real binary path. Do not interpret the mere presence of `var/run/freeswitch/freeswitch.pid` as proof of a running process; verify with `pgrep` and listening ports.
- When the user has applied for a cloud call-center/trunk service but approval is pending, skip SIP trunk/number fields temporarily and continue actively with non-provider blockers: FreeSWITCH local runtime, FunASR/local ASR readiness, TTS provider credentials, LLM account config, recording paths, API white lists, and DB-backed system params.
- In `easycallcenter365`-style schemas, useful DB-backed config tables include `cc_params` (ESL, ASR engine, paths, white lists), `cc_gateways` (SIP/gateway/caller config), `cc_llm_agent_account` (LLM API key/model/prompts), `cc_inbound_llm_account` (DID/callee-to-agent/TTS/ASR mapping), and `cc_tts_aliyun` (voice catalog). Inspect SQL seed data to infer required external keys before asking the user.
- For provider/account guidance, present one configuration domain at a time when the user asks to proceed stepwise: first phone/trunk, then ASR/TTS, then LLM, then storage/monitoring. Avoid dumping the full production checklist unless requested.
- CLI safety/tooling pitfall: some harnesses reject `docker exec ... mysql ...` as interactive even with `-i`/`-T`. If that happens, change approach instead of looping: use container health, TCP probes, logs, or a temporary non-interactive script/container only if needed.
- Even after the HTTP service starts, background listener threads can throw exceptions when external telephony dependencies are absent. Treat HTTP health as “service shell is up”, not full business readiness.

## Follow-up pattern: adding local telephony dependencies without external accounts

When the user later provides a vendor/offline bundle for the same class of legacy telephony app, solve everything that does not require external accounts/keys before asking for credentials:

1. Inventory the bundle with file sizes and paths; look for `freeswitch*.tar`, `FreeSWITCH*.zip`, `freeswitch*.sql`, FunASR image/model archives, startup scripts, and deployment docs.
2. Load offline Docker images with `docker load -i`. If the loaded image is dangling (`<none>:<none>`), inspect or identify the SHA and tag it to a stable local name, e.g. `docker tag sha256:... funasr-runtime-sdk-online-cpu:0.1.9`, instead of using a short image ID that Docker may try to pull from Docker Hub.
3. If `/home` is root-owned and the agent cannot create `/home/freeswitch`, deploy under a writable user-owned path such as `/home/szd/freeswitch` and bind-mount it to the path expected inside the container (`/usr/local/freeswitchvideo`).
4. Avoid destructive database imports when approvals block `DROP DATABASE`; use `CREATE DATABASE IF NOT EXISTS ...; USE ...;` plus the vendor SQL, or ask before resetting state.
5. For a FreeSWITCH container that uses `--network=host`, keep FreeSWITCH configs pointed at `127.0.0.1` for host services (MySQL/FunASR) because from that container localhost is the host namespace.
6. For Java/GUI containers running on a Compose bridge network, set the application’s FreeSWITCH ESL host to the host bridge gateway (often `172.17.0.1`) rather than `127.0.0.1`; validate by logs showing `connect remote server [172.17.0.1:8021] success`.
7. For FunASR offline bundles, extract models, copy/start script into the model mount, load the runtime image, tag it, then run with host networking on the configured port (commonly `2710`). Wait for logs like `asr model init finished. listen on port:2710` before declaring it ready.
8. Restart dependent Java services after changing DB-backed parameters, then verify ports and logs, not just container status.

Useful validation signals:

- FreeSWITCH: `8021` open and backend/GUI ESL auth success in logs.
- FunASR: `2710` open and model init finished in `asrlog_*.out`.
- Java backend: `/actuator/health` returns `UP` and websocket server starts.
- GUI: login page returns HTTP 200.

Still report remaining blockers separately: SIP trunk/phone gateway, real TTS credentials, real ASR cloud credentials if not using local FunASR, AI-agent keys/tokens, and any commercial license limits.

## Reporting distinction

For call-center/telephony applications, final status should distinguish:

- Local deployability: containers start, DB initializes, HTTP endpoints/login pages respond.
- Full business readiness: FreeSWITCH/ESL, SIP trunk/phone gateway, TTS/ASR cloud credentials, AI-agent/Coze tokens, recording storage, and production secrets are configured.

## Example verification commands

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker logs --tail 120 SERVICE_NAME
curl -sS http://127.0.0.1:PORT/context-path/actuator/health
curl -sS -L http://127.0.0.1:ADMIN_PORT/ | head
```
