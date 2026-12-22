// A browser abort can have a numeric DOMException.code. Only a decoded
// server response can tell the caller that a write was refused.
export async function fetchJson(path, options, timeoutMs = 10000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(path, {...options, signal: controller.signal});
    const body = response.status === 204 ? null : await response.json();
    return {response, body};
  } catch (cause) {
    throw Object.assign(new Error('Request interrupted', {cause}), {code: 'network'});
  } finally {
    clearTimeout(timer);
  }
}

// One user action sends exactly one mutation. A lost response never causes a POST replay.
export async function submitOnce(send, reconcile) {
  let outcome;
  try {
    outcome = {ok: true, result: await send()};
  } catch (error) {
    outcome = {ok: false, error};
  }
  try {
    await reconcile();
    outcome.reconciled = true;
  } catch (error) {
    outcome.reconciled = false;
    outcome.reconcileError = error;
  }
  return outcome;
}
