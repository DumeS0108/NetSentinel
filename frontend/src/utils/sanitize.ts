/**
 * Assainit les chaînes issues du réseau ou de fichiers logs avant affichage JSX.
 * Supprime les caractères de contrôle ASCII et les overrides bidirectionnels Unicode (RLO/LRO).
 */
const UNSAFE_CONTROL_RE = /[\u0000-\u0009\u000B-\u001F\u007F-\u009F\u202A-\u202E\u2066-\u2069]/g

export function sanitizeDisplayText(
  value: string | null | undefined,
  maxLen = 500,
): string {
  if (!value) return ''
  return value.replace(UNSAFE_CONTROL_RE, '').slice(0, maxLen)
}
