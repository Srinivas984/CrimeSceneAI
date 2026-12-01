import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile } from 'node:fs/promises'
const output = `demo/validation/coverage-${Date.now()}`
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } })
await context.addInitScript(token => localStorage.setItem('forensic_access_token', token), process.env.SCENE_VALIDATION_TOKEN)
const page = await context.newPage(), result = { output, errors: [] }
page.on('pageerror', e => result.errors.push(e.message))
try {
  await page.goto('http://127.0.0.1:5173/cases/c2014e28-36cb-4ed6-ad17-c0c9f3c5c14f/scene')
  await page.getByRole('link', { name: 'Wider-camera photo-textured reconstruction' }).click()
  await page.getByText('Estimated photo-textured reconstruction loaded', { exact: true }).waitFor({ timeout: 90000 })
  await page.locator('canvas').screenshot({ path: `${output}/surface.png` })
  result.surfaceLoaded = true
  result.authoredLabelAbsent = await page.getByText('Synthetic ground-truth geometry loaded', { exact: true }).count() === 0
  await page.getByRole('button', { name: 'Recovered point cloud', exact: true }).click()
  await page.getByText(/Point cloud · .*rendered vertices/).waitFor({ timeout: 60000 })
  result.cloudLoaded = true
  await page.getByRole('button', { name: 'Estimated surface', exact: true }).click()
  await page.getByText('Estimated photo-textured reconstruction loaded', { exact: true }).waitFor({ timeout: 60000 })
  const response = await context.request.get('http://127.0.0.1:8000/api/demo/coverage/scene', { headers: { Authorization: `Bearer ${process.env.SCENE_VALIDATION_TOKEN}` } })
  const scene = await response.json()
  result.cameras = scene.cameras.length
  result.observations = scene.evidence.length
  result.registered = scene.evidence.filter(e => e.position).length
  if (result.cameras !== 120 || result.errors.length || !result.authoredLabelAbsent) throw new Error('Coverage validation failed')
} catch (e) {
  result.failure = e.message
  process.exitCode = 1
  await page.screenshot({ path: `${output}/failure.png` }).catch(() => {})
} finally {
  await writeFile(`${output}/results.json`, JSON.stringify(result, null, 2))
  console.log(JSON.stringify(result))
  await browser.close()
}
