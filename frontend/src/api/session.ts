const STORAGE_KEY = "steuerassistent-session-id";

/**
 * Pseudonymous id used only to group a visitor's analytics events together.
 * Random, stored locally, tied to no account or personal identifier.
 */
export function getSessionId(): string {
  let id = localStorage.getItem(STORAGE_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(STORAGE_KEY, id);
  }
  return id;
}
