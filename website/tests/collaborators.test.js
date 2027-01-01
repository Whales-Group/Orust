const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../assets/collaborators.js"), "utf8");

function element() {
  return {
    children: [], textContent: "",
    append(...children) { this.children.push(...children); },
  };
}

function directory(fetch) {
  const status = element(), people = element(), heading = element(), description = element();
  const nodes = { "[data-status]": status, "[data-people]": people,
    "[data-heading]": heading, "[data-description]": description };
  const root = { dataset: { config: "../collaborators.json" }, querySelector: key => nodes[key] };
  const context = { document: { querySelector: () => null, createElement: element }, fetch, URL };
  vm.runInNewContext(script, context);
  return { load: () => context.loadDirectory(root), status, people, heading, description };
}

function response(data, link = "") {
  return { ok: true, status: 200, json: async () => data, headers: { get: () => link } };
}

test("loads public contributors across pages and deduplicates profiles", async () => {
  const calls = [];
  const view = directory(async url => {
    calls.push(url);
    if (url.endsWith(".json")) return response({ mode: "contributors", repository: "owner/repo" });
    if (url.includes("page=2")) return response([{ login: "ada" }, { login: "grace" }]);
    return response([{ login: "ada" }], '<https://api.github.com/repos/owner/repo/contributors?page=2>; rel="next"');
  });
  await view.load();
  assert.equal(calls.length, 3);
  assert.equal(view.people.children.length, 2);
  assert.equal(view.status.textContent, "");
});

test("uses the published collaborator snapshot without a public API request", async () => {
  let calls = 0;
  const view = directory(async () => {
    calls++;
    return response({ mode: "collaborators", people: [{ login: "ada" }, { login: "<script>" }] });
  });
  await view.load();
  assert.equal(calls, 1);
  assert.equal(view.heading.textContent, "Repository collaborators");
  assert.equal(view.people.children.length, 1);
});

test("shows a useful message if GitHub is unavailable", async () => {
  const view = directory(async url => url.endsWith(".json")
    ? response({ mode: "contributors", repository: "owner/repo" }) : { ok: false });
  await view.load();
  assert.match(view.status.textContent, /could not be loaded/);
});
