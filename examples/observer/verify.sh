set -euo pipefail
export RN_OBSERVER_PROJECT_ROOT="$PWD"
node_modules/.bin/rn-observe session get "${SESSION:?missing session}" > session.json
node - <<'JS'
const session = require('./session.json')
const fs = require('node:fs')
const files = fs.readdirSync('reports/smoke').filter(f => f.endsWith('.json'))
if (session.status !== 'complete' || session.id !== process.env.SESSION) throw Error('incomplete session')
if (files.length !== 1 || require('./reports/smoke/' + files[0]).outcome !== 'NOT_VERIFIED') {
  throw Error('expected precisely one unverified smoke report')
}
console.log('Session complete. Device runtime NOT_VERIFIED.')
JS
