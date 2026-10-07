import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile } from 'node:fs/promises'
const id = process.env.SCENE_VALIDATION_CASE
const token = process.env.SCENE_VALIDATION_TOKEN
if (!id || !token) throw new Error('Authorized local session and case are required')
const output = `demo/validation/detection-recovery-${Date.now()}`
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } })
await context.addInitScript(value => localStorage.setItem('forensic_access_token', value), token)
const page = await context.newPage(), result = { case_id: id, output, errors: [] }
page.on('pageerror', error => result.errors.push(error.message))
try {
  const headers = { Authorization: `Bearer ${token}` }
  const response = await context.request.get(`http://127.0.0.1:8000/api/cases/${id}`, { headers })
  if (!response.ok()) throw new Error(`Case HTTP ${response.status()}`)
  const data = await response.json()
  result.detections = data.detections.length
  result.classes = [...new Set(data.detections.map(d => d.object_name))].sort()
  if (result.detections !== 81 || result.classes.join(',') !== 'Gun,Hammer,Knife') throw new Error('Unexpected recovery observations')
  await page.goto(`http://127.0.0.1:5173/cases/${id}/storyboard`)
  await page.getByRole('button', { name: '02 Detected Evidence' }).click()
  await page.locator('[data-testid="detection-bounding-box"]').first().waitFor()
  await page.waitForFunction(() => [...document.querySelectorAll('[data-testid="detection-image-frame"] img')].slice(0, 2).every(i => i.complete && i.naturalWidth > 0))
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="detection-bounding-box"]').length === 81, null, { timeout: 60000 })
  result.storyboardRegistered = await page.getByText('3D Registered', { exact: true }).count()
  if (result.storyboardRegistered !== 81) throw new Error('Storyboard lost detection-to-graph registration links')
  result.boxes = await page.locator('[data-testid="detection-bounding-box"]').count()
  result.disclosure = await page.getByText(/DETECTION RECOVERY PREVIEW/).isVisible()
  await page.screenshot({ path: `${output}/storyboard.png` })
  const hammer = page.locator('article').filter({ has: page.getByRole('heading', { name: 'Hammer', exact: true }) }).first()
  await hammer.scrollIntoViewIfNeeded()
  await hammer.screenshot({ path: `${output}/hammer.png` })
  const pdf = await context.request.get(`http://127.0.0.1:8000/api/cases/${id}/report`, { headers })
  result.pdfStatus = pdf.status()
  const sceneResponse = await context.request.get(`http://127.0.0.1:8000/api/cases/${id}/scene`, { headers })
  const scene = await sceneResponse.json()
  result.referenceLink = scene.available_views.some(view => view.path === '/cases/showcase-reference/scene')
  const cloud = await context.request.get(`http://127.0.0.1:8000/api/assets/point-clouds/${id}/fused.ply`, { headers })
  result.cloudStatus = cloud.status()
  if (!result.referenceLink || result.cloudStatus !== 200) throw new Error('Missing reference link or dense cloud')
  result.registered = scene.evidence.filter(e => e.position).length
  result.cameras = scene.cameras.length
  await page.goto(`http://127.0.0.1:5173/cases/${id}/scene`)
  await page.getByText(/Estimated surface.*rendered vertices/).waitFor({ timeout: 90000 })
  await page.locator('canvas').screenshot({ path: `${output}/scene.png` })
  await page.goto(`http://127.0.0.1:5173/workspace/${id}`)
  await page.getByRole('button', { name: 'Reconstruction Intelligence', exact: true }).click()
  await page.getByRole('link', { name: /Complete Blender reference walkthrough/ }).waitFor()
  await page.getByRole('button', { name: 'Dense', exact: true }).click()
  await page.getByText('1,143,726 points', { exact: true }).waitFor({ timeout: 60000 })
  result.workspaceDenseRendered = true
  await page.locator('canvas').screenshot({ path: `${output}/workspace-dense.png` })
  if (!result.disclosure || result.boxes !== 81 || result.registered !== 81 || result.pdfStatus !== 200 || result.errors.length) throw new Error('Recovery browser checks failed')
} catch (error) {
  result.failure = error.message
  process.exitCode = 1
  await page.screenshot({ path: `${output}/failure.png` }).catch(() => {})
} finally {
  await writeFile(`${output}/results.json`, JSON.stringify(result, null, 2))
  console.log(JSON.stringify(result, null, 2))
  await browser.close()
}
