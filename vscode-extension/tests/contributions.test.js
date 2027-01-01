"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");

test("editor contributions associate ORust with its grammar, formatter and icon", async () => {
  const root = path.resolve(__dirname, "..");
  const manifest = JSON.parse(await fs.readFile(path.join(root, "package.json"), "utf8"));
  assert.equal(manifest.publisher + "." + manifest.name, "digitwhale.orust-vscode");
  const language = manifest.contributes.languages.find(item => item.id === "orust");
  assert.ok(language.extensions.includes(".or"));
  assert.equal(manifest.contributes.grammars[0].language, "orust");
  assert.equal(manifest.contributes.configurationDefaults["[orust]"]["editor.defaultFormatter"],
    manifest.publisher + "." + manifest.name);
  for (const icon of [language.icon.light, language.icon.dark, manifest.icon]) {
    assert.ok((await fs.stat(path.join(root, icon))).isFile());
  }
  const png = await fs.readFile(path.join(root, manifest.icon));
  assert.equal(png.subarray(1, 4).toString(), "PNG");
  assert.ok(png.readUInt32BE(16) >= 128 && png.readUInt32BE(20) >= 128);
  for (const icon of [language.icon.light, language.icon.dark]) {
    const image = await fs.readFile(path.join(root, icon));
    assert.equal(image.subarray(1, 4).toString(), "PNG");
    assert.deepEqual(image, png);
  }
  const themePath = path.resolve(root, manifest.contributes.iconThemes[0].path);
  const theme = JSON.parse(await fs.readFile(themePath, "utf8"));
  assert.equal(theme.fileExtensions.or, "_orust");
  assert.equal(theme.languageIds.orust, "_orust");
  assert.equal(theme.light.fileExtensions.or, "_orust");
  assert.equal(theme.light.languageIds.orust, "_orust");
  assert.deepEqual(await fs.readFile(path.resolve(path.dirname(themePath),
    theme.iconDefinitions._orust.iconPath)), png);
  for (const font of theme.fonts) {
    for (const source of font.src) {
      assert.ok((await fs.stat(path.resolve(path.dirname(themePath), source.path))).isFile());
    }
  }
  const zedTheme = JSON.parse(await fs.readFile(path.join(root, "../zed-extension/icon_themes/orust.json"), "utf8"));
  for (const item of zedTheme.themes) {
    const icon = item.file_icons[item.file_suffixes.or].path;
    const svg = await fs.readFile(path.join(root, "../zed-extension", icon), "utf8");
    assert.equal(svg, await fs.readFile(path.join(root, "icons/orust.svg"), "utf8"));
  }
});
