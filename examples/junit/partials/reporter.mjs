// Run with Node against a compiled checkout of dorny/test-reporter.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'

const source = resolve(process.argv[2], 'lib/parsers/java-junit/java-junit-parser.js')
const { JavaJunitParser } = await import(pathToFileURL(source))
const parser = new JavaJunitParser({ trackedFiles: [], parseErrors: true })
for (const [name, expected] of [
  ['partial', [1, 0, 1]],
  ['conflict', [1, 1, 0]],
  ['nested', [2, 1, 1]],
]) {
  const xml = readFileSync(new URL(name + '.xml', import.meta.url), 'utf8')
  const result = await parser.parse(name + '.xml', xml)
  const observed = [result.tests, result.passed, result.failed]
  console.log(name, observed, result.result)
  assert.deepEqual(observed, expected)
}
