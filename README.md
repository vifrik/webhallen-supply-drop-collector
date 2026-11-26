# webhallen supply drop

Container that logs in to webhallen.com, claims the weekly supply drop if one is waiting, then sleeps until the next drop (`nextDropTime` from Webhallen, +5 min) and claims again. After a failure it retries in 1 h.

Runs as a Portainer stack using the local image `webhallen:latest`.

## Files

- `claim.py` - the script
- `Dockerfile` - builds `webhallen:latest`
- `docker-compose.yml` - for building, and for running without Portainer (reads `.env`)
- `.env` - login (`WEBHALLEN_USERNAME`, `WEBHALLEN_PASSWORD`, quote the password with `'...'`)

## Portainer stack

    services:
      webhallen:
        image: webhallen:latest
        pull_policy: never
        container_name: webhallen
        restart: unless-stopped
        environment:
          TZ: Europe/Stockholm
          WEBHALLEN_USERNAME: ${WEBHALLEN_USERNAME}
          WEBHALLEN_PASSWORD: ${WEBHALLEN_PASSWORD}

Set `WEBHALLEN_USERNAME` and `WEBHALLEN_PASSWORD` under Environment variables (no quotes).

## Commands

Run from `~/services/webhallen`.

Rebuild after changing `claim.py` (then Update the stack in Portainer):

    docker compose build

Log:

    docker logs webhallen

Check status without claiming:

    set -a; . ./.env; python3 claim.py --dry-run

Claim now (it also checks on every start): restart the stack in Portainer, or

    docker restart webhallen
