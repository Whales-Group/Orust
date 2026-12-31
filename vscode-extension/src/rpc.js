"use strict";

class RpcConnection {
  constructor(child, onNotification, onError) {
    this.child = child;
    this.onNotification = onNotification;
    this.onError = onError;
    this.buffer = Buffer.alloc(0);
    this.pending = new Map();
    this.nextId = 1;
    this.closed = false;
    child.stdout.on("data", chunk => this.receive(chunk));
    child.on("error", error => this.close(error));
    child.on("exit", (code, signal) => this.close(new Error("Language server exited: " + (signal || code))));
    child.stdin.on("error", error => this.close(error));
  }

  send(message) {
    if (this.closed) throw new Error("Language server connection is closed");
    const body = Buffer.from(JSON.stringify({ jsonrpc: "2.0", ...message }), "utf8");
    this.child.stdin.write(Buffer.concat([Buffer.from("Content-Length: " + body.length + "\r\n\r\n"), body]));
  }

  notify(method, params) {
    this.send({ method, params });
  }

  request(method, params) {
    if (this.closed) return Promise.reject(new Error("Language server connection is closed"));
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      try { this.send({ id, method, params }); }
      catch (error) { this.pending.delete(id); reject(error); }
    });
  }

  receive(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    try {
      while (true) {
        const end = this.buffer.indexOf("\r\n\r\n");
        if (end < 0) {
          if (this.buffer.length > 8192) throw new Error("Invalid LSP header");
          return;
        }
        const header = this.buffer.subarray(0, end).toString("ascii");
        const match = /^Content-Length:\s*(\d+)\s*$/im.exec(header);
        if (!match) throw new Error("Missing LSP Content-Length");
        const length = Number(match[1]);
        if (length > 64 * 1024 * 1024) throw new Error("LSP message too large");
        if (this.buffer.length < end + 4 + length) return;
        const message = JSON.parse(this.buffer.subarray(end + 4, end + 4 + length).toString("utf8"));
        this.buffer = this.buffer.subarray(end + 4 + length);
        if (message.method && message.id !== undefined) {
          // The server may request configuration or capability registration.
          const result = message.method === "workspace/configuration"
            ? (message.params.items || []).map(() => null) : null;
          this.send({ id: message.id, result });
        } else if (message.method) {
          this.onNotification(message.method, message.params);
        } else if (this.pending.has(message.id)) {
          const pending = this.pending.get(message.id);
          this.pending.delete(message.id);
          if (message.error) pending.reject(new Error(message.error.message || "LSP request failed"));
          else pending.resolve(message.result);
        }
      }
    } catch (error) {
      this.close(error);
      this.child.kill();
    }
  }

  close(error) {
    if (this.closed) return;
    this.closed = true;
    for (const pending of this.pending.values()) pending.reject(error);
    this.pending.clear();
    this.onError(error);
  }
}

module.exports = { RpcConnection };
