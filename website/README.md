# ORust documentation website

The site is a dependency-free static build. Page content lives in `pages/`, grouped by start, language, reference, and project,
shared markup in `template.html`, and styles and scripts in `assets/`.
The build maps these source groups to stable page URLs and copies the editor's ORust icon into the output.

## Preview locally

From the repository root

```sh
python3 website/build.py
python3 website/check.py
python3 -m http.server 8000 --directory website/_site
```

Open http://localhost:8000/. The generated `website/_site/` directory is
ignored by Git. Rebuild after editing source files.

## Validate examples

Mark a complete ORust program with `data-orust-check` on its `pre` element.
Add `data-orust-test` to run its tests instead of only checking compilation.
For an example that needs Cargo dependencies, add a space-separated list such
as `data-orust-deps="serde_json@1"`. Keep fragments unmarked. Build the CLI
and run the example checks from the repository root

```sh
cargo build --locked --workspace
python3 website/check-examples.py
```

The checker uses a temporary Cargo project to run each example with
`orust check --offline` or `orust test --offline` against the local runtime.
The temporary project starts with the repository lockfile. Dependencies must
already be cached, including any extra crates declared by marked examples.
Pass `--cli path/to/orust` to select another CLI binary. CI runs these checks
alongside the site link checks and before tagging a release.

## Deploy

1. In the repository's **Settings → Pages → Build and deployment**, select
   **GitHub Actions** as the source.
2. Merge the site and workflow to `main`, or run **Documentation website**
   manually from `main` in Actions.
3. Open the deployment URL shown in the workflow's `github-pages` environment.

The workflow validates pull requests without deploying them. It publishes
only from `main`. The site uses relative links so it works under a project
path such as `/Orust/` and on a custom domain.


## Collaborators

The Collaborators page loads public GitHub contributors by default. This
includes accounts credited for commits and does not describe repository access.

To publish an actual collaborator snapshot, first review whether publishing
those account names is appropriate for the project. Then set the repository
Actions variable `PUBLISH_COLLABORATORS` to `true` and add the Actions secret
`ORUST_COLLABORATORS_TOKEN`. Use a fine-grained token with access to this
repository and the metadata read permission, from an account with the access
GitHub requires to list collaborators. The workflow reads the list on
`main`, publishes only account names, and refreshes it weekly. The token stays
in Actions and is never included in the site. Remove the variable to return
to the public contributors view on the next deployment.

GitHub documents the permissions for
[listing collaborators](https://docs.github.com/en/rest/collaborators/collaborators#list-repository-collaborators)
and [listing contributors](https://docs.github.com/en/rest/repos/repos#list-repository-contributors).
