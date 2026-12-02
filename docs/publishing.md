# Publish a standalone portfolio repository

Suggested repository name: **civic-relay**. Suggested description: *An event-time traffic observatory with durable pub/sub, deterministic replay, a four-actor UML model and a synthetic browser lab.* Suggested topics: `event-driven-architecture`, `software-design`, `fastapi`, `sqlite`, `uml`, `observability`.

## Use the delivered Git bundle (preserves history)

1. Download `civic-relay.bundle`. Create an **empty** repository you own on your preferred Git host. Do not initialize that empty remote with a README. Choose visibility yourself; private is a good default until you finish reviewing the project.
2. In a terminal already authenticated to your Git host, run the following. Replace `YOUR_REMOTE_URL` with your repository’s SSH or HTTPS clone URL. Never put a token in that URL or in source control.

```bash
git clone civic-relay.bundle civic-relay
cd civic-relay
git remote set-url origin YOUR_REMOTE_URL
git remote -v
git push -u origin main
git push origin v1.0.0-lab
```

The `origin` created by the first command initially points to the local bundle; changing it does **not** publish anything until you push. Do not force-push over an existing project. If you already initialized the remote, clone it separately and import the source on a new branch, then review the diff.

## Start from the source ZIP instead

Unzip `civic-relay-source.zip`, open its `civic-relay` directory, and use `git init -b main`, `git add .`, `git commit -m "Add Civic Relay traffic observatory"`, and `git remote add origin YOUR_REMOTE_URL`. Then push `main`. The source ZIP contains the CI configuration but not `.git` history.

## Before making the project public

Run the quickstart and tests; verify the image and diagram render in the hosted README. Choose a public reuse license if desired, and configure protected branches and required checks after the first CI run. The dashboard is not deployed by a Git push. Deploy it to a Python/container host only after reviewing the read-only demo boundary. Keep academic papers and course submissions out of the public repo unless your university permits sharing them.
