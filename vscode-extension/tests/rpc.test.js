"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { EventEmitter } = require("node:events");
const { PassThrough } = require("node:stream");
const { RpcConnection } = require("../src/rpc");

function fixture() {
  const child = new EventEmitter();
  child.stdout = new PassThrough();
  child.stdin = new PassThrough();
  child.kill = () => {};
  const notifications = [], errors = [];
  const rpc = new RpcConnection(child, (...args) => notifications.push(args), e => errors.push(e));
  return { child, rpc, notifications, errors };
}
function frame(value) {
  const body = Buffer.from(JSON.stringify(value));
  return Buffer.concat([Buffer.from("Content-Length: " + body.length + "\r\n\r\n"), body]);
}

test("handles fragmented UTF-8 messages and multiple frames", async () => {
  const { child, rpc, notifications } = fixture();
  const response = rpc.request("test", {});
  const bytes = Buffer.concat([
    frame({ jsonrpc: "2.0", method: "notice", params: "é" }),
    frame({ jsonrpc: "2.0", id: 1, result: "✓" })
  ]);
  for (const byte of bytes) child.stdout.write(Buffer.from([byte]));
  assert.equal(await response, "✓");
  assert.deepEqual(notifications, [["notice", "é"]]);
});

test("rejects pending requests when the server exits", async () => {
  const { child, rpc } = fixture();
  const response = rpc.request("test", {});
  child.emit("exit", 1, null);
  await assert.rejects(response, /exited/);
});

test("rejects malformed headers", () => {
  const { child, rpc, errors } = fixture();
  child.stdout.write("Wrong: 1\r\n\r\n");
  assert.equal(rpc.closed, true);
  assert.match(errors[0].message, /Content-Length/);
});
