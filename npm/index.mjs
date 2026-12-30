// Minimal zero-dependency WebAssembly loader for blood-rrule.

const encoder = new TextEncoder();
const decoder = new TextDecoder("utf-8", { fatal: true });
const I32_MAX = 2147483647;

/**
 * Instantiate the compiled blood-rrule WASM module from bytes or a Response.
 * Requires the module to export `memory`, `blood_alloc`, `blood_free`,
 * `rrule_validate`, and `rrule_expand` so guest linear memory is never clobbered.
 *
 * @param {BufferSource | Response | Promise<Response>} source
 */
export async function loadRrule(source) {
  let result;
  if (typeof WebAssembly.instantiateStreaming === "function" && source instanceof Response) {
    if (!source.ok) {
      throw new Error(`Failed to fetch blood-rrule WASM: HTTP ${source.status} ${source.statusText}`);
    }
    result = await WebAssembly.instantiateStreaming(source, {});
  } else {
    const resolved = await source;
    let bytes;
    if (resolved instanceof Response) {
      if (!resolved.ok) {
        throw new Error(`Failed to fetch blood-rrule WASM: HTTP ${resolved.status} ${resolved.statusText}`);
      }
      bytes = await resolved.arrayBuffer();
    } else {
      bytes = resolved;
    }
    result = await WebAssembly.instantiate(bytes, {});
  }

  const {
    memory,
    __wasm_call_ctors,
    blood_alloc,
    blood_free,
    rrule_validate,
    rrule_expand,
  } = result.instance.exports;
  if (!(memory instanceof WebAssembly.Memory)) {
    throw new Error("blood-rrule WASM module must export linear `memory`");
  }
  if (typeof rrule_validate !== "function" || typeof rrule_expand !== "function") {
    throw new Error("blood-rrule WASM module must export `rrule_validate` and `rrule_expand`");
  }
  if (typeof blood_alloc !== "function" || typeof blood_free !== "function") {
    throw new Error(
      "blood-rrule WASM module must export `blood_alloc` and `blood_free` " +
        "(refusing to write at linear memory offset 0 to avoid corrupting guest memory)"
    );
  }
  if (typeof __wasm_call_ctors === "function") {
    __wasm_call_ctors();
  }

  function allocAndWrite(bytes) {
    const size = bytes.length > 0 ? bytes.length : 1;
    const ptr = blood_alloc(size, 16) >>> 0;
    if (ptr === 0) {
      throw new Error(`blood_alloc(${size}, 16) returned NULL`);
    }
    if (ptr + bytes.length > memory.buffer.byteLength) {
      blood_free(ptr, size);
      throw new RangeError(
        `Allocated region [${ptr}, ${ptr + bytes.length}) exceeds WASM memory (${memory.buffer.byteLength} bytes)`
      );
    }
    const view = new Uint8Array(memory.buffer);
    view.set(bytes, ptr);
    return { ptr, size, len: bytes.length };
  }

  function allocBuffer(size) {
    const ptr = blood_alloc(size, 16) >>> 0;
    if (ptr === 0) {
      throw new Error(`blood_alloc(${size}, 16) returned NULL`);
    }
    if (ptr + size > memory.buffer.byteLength) {
      blood_free(ptr, size);
      throw new RangeError(
        `Allocated buffer [${ptr}, ${ptr + size}) exceeds WASM memory (${memory.buffer.byteLength} bytes)`
      );
    }
    return ptr;
  }

  let retired = false;

  function ensureActive() {
    if (retired) {
      throw new Error("Blood WASM instance was retired after a trap; recreate it with loadRrule().");
    }
  }

  return {
    /**
     * Validate an RFC 5545 RRULE string.
     * @param {string} rule
     * @returns {boolean}
     */
    validate(rule) {
      ensureActive();
      if (typeof rule !== "string") {
        throw new TypeError("rule must be a string");
      }
      const ruleBytes = encoder.encode(rule);
      const ruleAlloc = allocAndWrite(ruleBytes);
      let trapped = false;
      try {
        try {
          return rrule_validate(ruleAlloc.ptr, ruleAlloc.len) === 0;
        } catch (err) {
          if (err instanceof WebAssembly.RuntimeError) {
            trapped = true;
            retired = true;
          }
          throw err;
        }
      } finally {
        // Blood v0.0.27 retires freestanding wasm32 instances on trap; calling blood_free would re-trap.
        if (!trapped) {
          blood_free(ruleAlloc.ptr, ruleAlloc.size);
        }
      }
    },

    /**
     * Expand an RFC 5545 RRULE starting from dtstart.
     * @param {string} rule
     * @param {string} dtstart
     * @param {number} [maxCount=100]
     * @param {number} [bufSize=16384]
     * @returns {string[]}
     */
    expand(rule, dtstart, maxCount = 100, bufSize = 16384) {
      ensureActive();
      if (typeof rule !== "string") {
        throw new TypeError("rule must be a string");
      }
      if (typeof dtstart !== "string") {
        throw new TypeError("dtstart must be a string");
      }
      if (!Number.isInteger(maxCount) || maxCount <= 0 || maxCount > I32_MAX) {
        throw new RangeError("maxCount must be an integer between 1 and 2147483647");
      }
      if (!Number.isInteger(bufSize) || bufSize <= 0 || bufSize > I32_MAX) {
        throw new RangeError("bufSize must be an integer between 1 and 2147483647");
      }

      const ruleAlloc = allocAndWrite(encoder.encode(rule));
      let dtAlloc = null;
      let outPtr = 0;
      let trapped = false;
      try {
        dtAlloc = allocAndWrite(encoder.encode(dtstart));
        outPtr = allocBuffer(bufSize);
        let written;
        try {
          written = rrule_expand(
            ruleAlloc.ptr,
            ruleAlloc.len,
            dtAlloc.ptr,
            dtAlloc.len,
            maxCount,
            outPtr,
            bufSize
          );
        } catch (err) {
          if (err instanceof WebAssembly.RuntimeError) {
            trapped = true;
            retired = true;
          }
          throw err;
        }
        if (!Number.isInteger(written) || written < 0) {
          throw new Error(`blood-rrule error code: ${written}`);
        }
        if (written > bufSize) {
          throw new RangeError(`rrule_expand reported invalid byte count: ${written} > ${bufSize}`);
        }
        if (written === 0) {
          return [];
        }
        if (outPtr + written > memory.buffer.byteLength) {
          throw new RangeError(
            `Output slice [${outPtr}, ${outPtr + written}) exceeds WASM memory (${memory.buffer.byteLength} bytes)`
          );
        }
        const out = new Uint8Array(memory.buffer, outPtr, written);
        return decoder.decode(out).split("\n");
      } finally {
        if (!trapped) {
          if (outPtr > 0) {
            blood_free(outPtr, bufSize);
          }
          if (dtAlloc !== null) {
            blood_free(dtAlloc.ptr, dtAlloc.size);
          }
          blood_free(ruleAlloc.ptr, ruleAlloc.size);
        }
      }
    },
  };
}
