// Vulnerable SQLi fixture (safe local demo; do not deploy).
export function findUser(db: any, userId: string) {
  // VULNERABLE: string-concatenated SQL.
  return db.query("SELECT * FROM users WHERE id = " + userId);
}
