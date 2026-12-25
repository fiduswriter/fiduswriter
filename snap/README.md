# Fidus Writer snap packaging

Snapcraft packaging for Fidus Writer. The `snapcraft.yaml` and the snap-only
files in `../src/` live in this repository now. The Python/Django source is
fetched from `fiduswriter-server-backend` during the snap build.

Large parts of this package are based on
[Snappy Nextcloud](https://github.com/nextcloud/nextcloud-snap).

## Building locally

From the repository root:

```bash
./build_clean.sh
```

Or, while iterating:

```bash
snapcraft pack
```

The snap builds against the backend's `main` branch by default. To build a
specific backend tag, change `source-branch: main` to `source-tag: <tag>` under
the `fiduswriter` part before building.

## CI / publishing

`.github/workflows/snap.yml` builds amd64 and arm64 snaps on GitHub runners:

- tags matching `alpha`, `beta`, `rc`, `RC` or `dev` are published to `edge`
- stable tags are published to `stable,candidate,beta`
- `workflow_dispatch` allows choosing the target channel(s) (default `edge`)

The workflow uploads the `.snap` as a workflow artifact and publishes to the
Snap Store when the `SNAPCRAFT_STORE_CREDENTIALS` repository secret is set. The
secret value is generated with:

```bash
snapcraft export-login --snaps=fiduswriter \
  --acls=package_access,package_push,package_update,package_release \
  -
```

## 5.0 notes

Fidus Writer 5.0 uses the client-side LingoTweaker checker, so the snap no
longer includes the Java LanguageTool server or its systemd app. Existing
4.1.x installations are migrated by `src/migrations/migrations/5.0.0/`, which
removes the obsolete `languagetool` app and `LT_PORT`/`LT_URL` settings from
`configuration.py` before the new version starts.

Since 5.0.1 the snap bundles the 5.0 plugin releases and the `llm` plugin
(migrations in `src/migrations/migrations/5.0.1/` enable `llm` and remove
legacy `phplist` symlinks that shadow the packaged app). Since 5.0.2 the snap
also builds and bundles the native Rust websocket route (`native/` in the
backend repo) over Aethonan's extension module so collaborative editing uses
the Rust WebSocket server.
