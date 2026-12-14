# Sandbox (T3.2)

The coding agent runs in a container that can reach the model and nothing else.

```
runner (Mac, holds the GitHub token)
  │  docker run  -v runner/checkouts/issue-N:/work
  ▼
agent container ── factory-sandbox (internal, no route out) ── factory-proxy ── api.anthropic.com:443
```

- `compose.yml` creates the `factory-sandbox` network (`internal: true`), the `factory-proxy` container (tinyproxy, on both networks) and the `factory-agent` image. `scripts/start-runner.sh` runs `docker compose up -d --build`.
- `proxy/filter` is the allowlist: `api.anthropic.com` only, port 443 only. Everything else gets `403`.
- The agent container gets only its own checkout. It has no home folder, SSH keys, `gh` token or Keychain, and no git remote. It logs in with `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`, in `.env`).
- Containers run as the non-root user `agent`, with no capabilities, `no-new-privileges`, a read-only image, and pids and memory limits.
- If `~/Developer/wow-ui-source` exists (a clone of the `forever` branch of Gethe/wow-ui-source), it is mounted read-only at `/ref/wow-ui-source`, so the agent can check WoW APIs without network. `start-runner.sh` updates it on the host (T3.3).
- The runner fetches `issue-N` from the checkout into its own repo (`refs/factory/issue-N`) and pushes from there.
- The image also has the .NET SDK, with the NuGet packages for `projects/Survivor/Tests` restored at build time (`nuget/Restore.csproj`), because there is no network at run time. Keep its versions equal to the test project's; a runner test checks it.
- The runner's checks (unit tests, luajit, `dotnet test`) run on a clean checkout of that commit, in a container with `--network none`.

## Check it by hand

```sh
# Must fail: 403 Filtered
docker run --rm --network factory-sandbox factory-agent python3 -c 'import socket;s=socket.create_connection(("factory-proxy",3128));s.send(b"CONNECT github.com:443 HTTP/1.1\r\n\r\n");print(s.recv(100))'
# Must fail: no route, no DNS
docker run --rm --network factory-sandbox factory-agent getent hosts github.com
```

`RUNNER_SANDBOX=off` runs the agent and checks on the host as in Basic B. The unit tests use it.
