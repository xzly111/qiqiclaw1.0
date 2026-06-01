# FreeSWITCH / EasyCallCenter365 deployment audit notes

Use this reference when auditing a self-hosted phone robot stack built around EasyCallCenter365 + FreeSWITCH + Docker services.

## Key checks

1. Inventory services and ports:
   - `docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'`
   - `ss -lntup | grep -E ':8021|:5060|:5080|:8880|:8899|:1081|:3306|:2710|:10095'`

2. Verify FreeSWITCH ESL before testing higher layers:
   - connect to `127.0.0.1:8021`
   - send `auth ClueCon\n\n`
   - expect `+OK accepted`

3. Verify backend-to-FreeSWITCH config from the database, not only source files:
   - `cc_params.param_code` holds runtime parameters; do not query by `param_name`.
   - Important codes: `event-socket-ip`, `event-socket-port`, `event-socket-pass`, `fs-deploy-type`, `fs_conf_directory`, `fs-root-directory`, `fs-deploy-native-start-up-script`, `fs_log_file_path`, `call-center-server-ip-addr`, `robot-asr-type`, `fs_call_asr_enabled`.
   - In Docker, backend may need to reach host FreeSWITCH via `172.17.0.1:8021`, not `127.0.0.1`.

4. FreeSWITCH install/path consistency:
   - source of truth may be actual install path, e.g. `/home/szd/freeswitch`, not old packaged paths such as `/usr/local/freeswitchvideo`.
   - Update DB paths used by GUI/backend if actual FreeSWITCH is native rather than containerized.

5. SIP readiness is separate from ESL readiness:
   - ESL 8021 working does not prove SIP works.
   - `api sofia status` must work; `-ERR sofia Command not found!` means `mod_sofia` is not loaded.
   - 5060/5080 should listen after profiles load.
   - Check logs for `Error Loading module ... mod_sofia.so` and unresolved symbols.

6. Common FreeSWITCH dependency failures seen on newer Ubuntu:
   - old `libpcre.so.3` may be absent from repos; FreeSWITCH built against PCRE1 can fail with PCRE2 compatibility symlinks (`undefined symbol: pcre_free`). Use a real PCRE1 library, not a `libpcre2-posix` symlink.
   - ABI mismatches can break modules: `mod_sofia.so: undefined symbol: tptag_socket_keepalive`, `mod_spandsp.so: undefined symbol: t31_at_rx_free_space`, missing `libopencore-amrnb.so.0`, missing `libavformat.so.59`.

7. FunASR checks:
   - container running is not enough.
   - confirm exposed/listening port and FreeSWITCH `funasr.conf.xml` URL match the reachable address.
   - `mod_funasr` loaded only proves module load, not end-to-end ASR recognition.

## Scoping user questions

When the user clarifies that they are excluding voice configuration, TTS/ASR, knowledge base, phone answering/calling, SIP lines, or TCCC/provider details, narrow the answer to the non-telephony platform baseline:
- containers are up and stable
- GUI/backend ports respond
- MySQL schema/config tables exist
- FreeSWITCH core and ESL are reachable if backend depends on ESL
- backend logs show current ESL success after any restart
- runtime config paths match the actual FreeSWITCH installation

In that narrowed scope, do not repeat SIP/ASR/TTS/module blockers as if they prevent the baseline from being complete. Mention them only as deliberately excluded follow-up work.

## Pitfalls

- Do not declare “all non-provider config complete” merely because backend, GUI, MySQL, and ESL are up. SIP profiles, runtime DB params, ASR reachability, and FreeSWITCH module load errors must be checked when telephony readiness is in scope.

- EasyCallCenter365 runtime config can differ from source defaults and SQL seed files; query the live MySQL container.
- `docker exec mysql -pPASSWORD` may be blocked as interactive by QiQi tooling; use `sh -lc 'MYSQL_PWD=... mysql ...'` with `pty=true` if needed.
- FreeSWITCH log errors from before restart can mislead. After a fix, restart and inspect the latest log tail plus live ports.
