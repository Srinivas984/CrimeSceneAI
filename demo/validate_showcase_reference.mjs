import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile } from 'node:fs/promises'
const output = `demo/validation/showcase-reference-${Date.now()}`
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true })
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } })
await context.addInitScript(token => localStorage.setItem('forensic_access_token', token), process.env.SCENE_VALIDATION_TOKEN)
const page = await context.newPage(), result = { errors: [] }
page.on('pageerror', error => result.errors.push(error.message))
try {
  await page.goto('http://127.0.0.1:5173/cases/14c4bff4-9c29-4ca7-8dda-307b33504675/scene')
  await page.getByRole('link', { name: 'Complete Blender reference walkthrough — synthetic', exact: true }).click()
  result.sourceCaseLink = page.url().endsWith('/cases/showcase-reference/scene')
  await page.getByText('Synthetic ground-truth geometry loaded', { exact: true }).waitFor({ timeout: 90000 })
  result.disclosure = await page.getByText('SYNTHETIC GROUND TRUTH · authored geometry', { exact: true }).isVisible()
  await page.getByRole('button', { name: /T001/ }).click()
  result.noFabricatedDetectionLink = await page.getByRole('button', { name: 'View detection', exact: true }).isDisabled()
  await page.getByRole('button', { name: 'Walkthrough', exact: true }).click()
  await page.locator('canvas').dblclick({ position: { x: 350, y: 220 } })
  await page.waitForTimeout(400)
  const before = await page.locator('.scene-coordinate').textContent()
  await page.keyboard.down('KeyW'); await page.waitForTimeout(500); await page.keyboard.up('KeyW')
  await page.keyboard.press('Escape'); await page.waitForTimeout(300)
  const after = await page.locator('.scene-coordinate').textContent()
  result.movement = { before, after, moved: before !== after }
  await page.screenshot({ path: `${output}/walkthrough.png`, fullPage: true })
  result.returnLink = await page.getByRole('link', { name: /Open recovered case/ }).getAttribute('href')
  await page.getByRole('button', { name: 'Photo 01', exact: true }).click()
  await page.locator('.scene-comparison img').waitFor({ timeout: 15000 })
  result.photoLoaded = await page.locator('.scene-comparison img').evaluate(img => img.complete && img.naturalWidth > 0)
  if (!result.disclosure || !result.movement.moved || !result.photoLoaded || !result.sourceCaseLink || !result.noFabricatedDetectionLink || result.errors.length) throw new Error('Reference browser checks failed')
} catch (error) {
  result.failure = error.message
  await page.screenshot({ path: `${output}/failure.png`, fullPage: true }).catch(() => {})
  process.exitCode = 1
} finally {
  await writeFile(`${output}/results.json`, JSON.stringify(result, null, 2))
  console.log(JSON.stringify({ output, ...result }))
  await browser.close()
}
