const directory = document.querySelector("[data-collaborators]");

function addProfile(container, person) {
  if (!person || typeof person.login !== "string" || !/^[a-z0-9-]+(?:\[bot\])?$/i.test(person.login)) return;
  const card = document.createElement("a");
  card.className = "person-card";
  card.href = "https://github.com/" + encodeURIComponent(person.login);
  const avatar = document.createElement("img");
  avatar.alt = "";
  avatar.width = 48;
  avatar.height = 48;
  avatar.loading = "lazy";
  avatar.src = "https://github.com/" + encodeURIComponent(person.login) + ".png?size=96";
  const name = document.createElement("strong");
  name.textContent = person.login;
  card.append(avatar, name);
  container.append(card);
}

async function loadDirectory(root) {
  const status = root.querySelector("[data-status]");
  const people = root.querySelector("[data-people]");
  try {
    const response = await fetch(root.dataset.config);
    if (!response.ok) throw new Error("Configuration unavailable");
    const config = await response.json();
    let profiles;
    if (config.mode === "collaborators") {
      root.querySelector("[data-heading]").textContent = "Repository collaborators";
      root.querySelector("[data-description]").textContent =
        "Profiles published by the project maintainers from the repository collaborator list.";
      profiles = config.people;
    } else if (config.mode === "contributors" && /^[\w.-]+\/[\w.-]+$/.test(config.repository)) {
      profiles = [];
      let url = "https://api.github.com/repos/" + config.repository + "/contributors?per_page=100";
      const visited = new Set();
      while (url && !visited.has(url)) {
        visited.add(url);
        const result = await fetch(url, { headers: { Accept: "application/vnd.github+json" } });
        if (!result.ok) throw new Error("GitHub API unavailable");
        const batch = result.status === 204 ? [] : await result.json();
        if (!Array.isArray(batch)) throw new Error("Unexpected GitHub response");
        profiles.push(...batch);
        const next = (result.headers.get("Link") || "").match(/<([^>]+)>;\s*rel="next"/);
        url = next && new URL(next[1]).origin === "https://api.github.com" ? next[1] : null;
      }
    } else {
      throw new Error("Invalid directory configuration");
    }
    if (!Array.isArray(profiles)) throw new Error("Invalid profile list");
    const seen = new Set();
    for (const profile of profiles) {
      if (profile && !seen.has(profile.login)) {
        addProfile(people, profile);
        seen.add(profile.login);
      }
    }
    status.textContent = people.children.length ? "" : "No profiles are available yet.";
  } catch {
    status.textContent = "GitHub profiles could not be loaded. Please try again later.";
  }
}

if (directory) loadDirectory(directory);
