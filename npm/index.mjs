// Minimal zero-dependency WebAssembly loader for blood-rrule.

const encoder = new TextEncoder();
const decoder = new TextDecoder();

/**
 * Instantiate the compiled blood-rrule WASM module from bytes or a URL/Response.
 * @param {BufferSource | Response | Promise<Response>} source
 */
export async function loadRrule(source) {
  let result;
  if (typeof WebAssembly.instantiateStreaming === "function" && source instanceof Response) {
    result = await WebAssembly.instantiateStreaming(source, {});
  } else {
    const resolved = await source;
    const bytes =
      resolved instanceof Response
        ? await resolved.arrayBuffer()
        : resolved;
    result = await WebAssembly.instantiate(bytes, {});
  }

  const { memory, rrule_validate, rrule_expand } = result.instance.exports;

  function writeBytes(target, offset) {
    const view = new Uint8Array(memory.buffer);
    view.set(target, offset);
    return target.length;
  }

  return {
    /**
     * Validate an RFC 5545 RRULE string.
     * @param {string} rule
     * @returns {boolean}
     */
    validate(rule) {
      const bytes = encoder.encode(rule);
      const len = writeBytes(bytes, 0);
      return rrule_validate(0, len) === 0;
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
      const ruleBytes = encoder.encode(rule);
      const dtBytes = encoder.encode(dtstart);
      const rulePtr = 0;
      const dtPtr = rulePtr + ruleBytes.length;
      const outPtr = dtPtr + dtBytes.length;
      writeBytes(ruleBytes, rulePtr);
      writeBytes(dtBytes, dtPtr);
      const written = rrule_expand(
        rulePtr,
        ruleBytes.length,
        dtPtr,
        dtBytes.length,
        maxCount,
        outPtr,
        bufSize
      );
      if (written < 0) {
        throw new Error(`blood-rrule error code: ${written}`);
      }
      if (written === 0) {
        return [];
      }
      const out = new Uint8Array(memory.buffer, outPtr, written);
      return decoder.decode(out).split("\n");
    },
  };
}
