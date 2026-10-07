// Local authenticated workspace regression proof. The caller supplies an ephemeral token in memory.
import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'

const caseId = process.env.WORKSPACE_CASE_ID
const token = process.env.SCENE_VALIDATION_TOKEN
if (!caseId || !token) throw new Error('WORKSPACE_CASE_ID and SCENE_VALIDATION_TOKEN are required')
const output = path.resolve('demo/generated/workspace-regression')
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
const context = await browser.newContext({ viewport: { width: 1600, height: 1050 } })
await context.addInitScript(value => localStorage.setItem('forensic_access_token', value), token)
const page = await context.newPage(); const result = { caseId, screenshots: [], errors: [] }
page.on('pageerror', error => result.errors.push(error.message))
try {
  await page.goto(`http://127.0.0.1:5173/workspace/${caseId}`, { waitUntil: 'networkidle', timeout: 60000 })
  await page.getByText('Case details', { exact: true }).waitFor({ timeout: 60000 })
  await page.screenshot({ path: path.join(output, '01-overview.png'), fullPage: true }); result.screenshots.push('01-overview.png')
  for (const [label, file] of [['Intelligence', '02-intelligence.png'], ['AI Investigator', '03-ai-investigator.png'], ['Reconstruction Intelligence', '04-reconstruction-intelligence.png']]) {
    await page.getByRole('button', { name: label, exact: true }).click()
    await page.waitForTimeout(1200)
    await page.screenshot({ path: path.join(output, file), fullPage: true }); result.screenshots.push(file)
  }
  result.workspaceLoaded = true
} catch (error) { result.failure = error.message; await page.screenshot({ path: path.join(output, 'failure.png'), fullPage: true }).catch(() => {}) }
await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2))
await browser.close()
console.log(JSON.stringify(result, null, 2))
if (result.failure) process.exitCode = 1
