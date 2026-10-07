import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile, stat, readFile } from 'node:fs/promises'
import path from 'node:path'
const id=process.env.SCENE_VALIDATION_CASE,token=process.env.SCENE_VALIDATION_TOKEN
if(!id||!token)throw new Error('Existing case and ephemeral authorized session required')
const output=path.resolve('demo/validation',`completed-case-${Date.now()}`)
await mkdir(output,{recursive:true})
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
const context=await browser.newContext({viewport:{width:1800,height:1100},acceptDownloads:true})
await context.addInitScript(value=>localStorage.setItem('forensic_access_token',value),token)
const page=await context.newPage(),result={case_id:id,output,errors:[]}
page.on('pageerror',error=>result.errors.push(error.message))
try{
  const headers={Authorization:`Bearer ${token}`}
  const manifest=await context.request.get(`http://127.0.0.1:8000/api/cases/${id}/scene`,{headers})
  if(!manifest.ok())throw new Error(`Manifest: ${manifest.status()}`)
  const scene=await manifest.json()
  result.scene={title:scene.title,cameras:scene.cameras.length,images:scene.images.length,observations:scene.evidence.length,registered:scene.evidence.filter(e=>e.position).length,quality:scene.quality}
  const denied=await context.request.get(`http://127.0.0.1:8000/api/assets/point-clouds/${id}/fused.ply`)
  result.unauthenticatedAssetStatus=denied.status()
  const pdf=await context.request.get(`http://127.0.0.1:8000/api/cases/${id}/report`,{headers})
  result.pdf={status:pdf.status(),bytes:(await pdf.body()).length}
  if(pdf.ok())await writeFile(path.join(output,'case-report.pdf'),await pdf.body())
  await page.goto(`http://127.0.0.1:5173/cases/${id}/scene`)
  const status=page.getByText(/Estimated surface.*rendered vertices/)
  await status.waitFor({timeout:90000});result.geometry=await status.textContent()
  await page.locator('canvas').screenshot({path:path.join(output,'room.png')})
  await page.screenshot({path:path.join(output,'scene-page.png'),fullPage:true})
  await page.locator('canvas').hover();await page.waitForTimeout(300)
  const beforeZoom=await page.locator('.scene-coordinate').textContent()
  await page.mouse.wheel(0,-250);await page.waitForTimeout(700)
  result.zoom=beforeZoom!==await page.locator('.scene-coordinate').textContent()
  await page.getByRole('button',{name:'Walkthrough',exact:true}).click()
  await page.locator('canvas').dblclick();await page.waitForTimeout(400)
  result.pointerLock=await page.evaluate(()=>Boolean(document.pointerLockElement))
  const beforeMove=await page.locator('.scene-coordinate').textContent()
  await page.keyboard.down('KeyW');await page.waitForTimeout(650);await page.keyboard.up('KeyW');await page.waitForTimeout(300)
  result.movement=beforeMove!==await page.locator('.scene-coordinate').textContent()
  await page.keyboard.press('Escape')
  await page.locator('.scene-camera-list button').first().click()
  await page.waitForFunction(()=>document.querySelector('.scene-comparison img')?.naturalWidth>0)
  result.sourcePhoto=true
  await page.getByRole('button',{name:'Playback / video',exact:true}).click()
  const downloadPromise=page.waitForEvent('download',{timeout:240000})
  await page.getByRole('button',{name:'Export as Video',exact:true}).click()
  await page.waitForTimeout(2500)
  await page.locator('canvas').screenshot({path:path.join(output,'recorded-caption.png')})
  const download=await downloadPromise,file=path.join(output,download.suggestedFilename())
  await download.saveAs(file)
  result.video={name:download.suggestedFilename(),bytes:(await stat(file)).size}
  result.video.decoded=await page.evaluate(async base64=>{
    const url=URL.createObjectURL(new Blob([Uint8Array.from(atob(base64),c=>c.charCodeAt(0))],{type:'video/webm'}))
    const video=document.createElement('video');video.src=url;video.muted=true
    await new Promise((resolve,reject)=>{video.onloadeddata=resolve;video.onerror=()=>reject(new Error('Invalid video'));setTimeout(()=>reject(new Error('Decode timeout')),10000)})
    const info={width:video.videoWidth,height:video.videoHeight};URL.revokeObjectURL(url);return info
  },(await readFile(file)).toString('base64'))
  result.exportRestored=await page.getByRole('button',{name:'Export as Video',exact:true}).isEnabled()
  if(result.errors.length||!result.zoom||!result.movement||!result.pointerLock||!result.exportRestored||result.pdf.status!==200||result.unauthenticatedAssetStatus!==401)throw new Error('Validation check failed')
}catch(error){result.failure=error.message;process.exitCode=1;await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}).catch(()=>{})}
finally{await writeFile(path.join(output,'results.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));await browser.close()}
