// Real Chrome/WebGL integration test; no API token is written to artifacts.
import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, writeFile, stat, readFile } from 'node:fs/promises'
import path from 'node:path'

const output=path.resolve(process.env.SCENE_VALIDATION_OUTPUT||'demo/generated-rich/diagnostics/calibrated/browser')
await mkdir(output,{recursive:true})
if(!process.env.SCENE_VALIDATION_TOKEN)throw new Error('Ephemeral local session required')
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
const context=await browser.newContext({viewport:{width:1600,height:1050},acceptDownloads:true})
await context.addInitScript(token=>localStorage.setItem('forensic_access_token',token),process.env.SCENE_VALIDATION_TOKEN)
const page=await context.newPage(),result={errors:[],authoredGeometryRequested:false}
page.on('pageerror',e=>result.errors.push(e.message))
page.on('request',r=>{if(r.url().includes('ground-truth.glb'))result.authoredGeometryRequested=true})
try{
  await page.goto('http://127.0.0.1:5173/cases/synthetic-calibrated/scene')
  const status=page.getByText(/Point cloud.*rendered vertices/)
  await status.waitFor({timeout:60000})
  result.geometry=await status.textContent()
  await page.screenshot({path:path.join(output,'reconstructed-room.png'),fullPage:true})
  await page.getByRole('button',{name:/E001/}).click()
  result.evidenceFallback=await page.getByText('Image-plane fallback',{exact:true}).isVisible()
  result.evidenceFocusDisabled=await page.getByRole('button',{name:'Focus evidence',exact:true}).isDisabled()
  await page.getByRole('button',{name:'View original evidence',exact:true}).click()
  await page.locator('.scene-comparison img').waitFor()
  await page.waitForFunction(()=>document.querySelector('.scene-comparison img')?.naturalWidth>0)
  await page.screenshot({path:path.join(output,'evidence-photo-fallback.png'),fullPage:true})
  if(!result.evidenceFallback||!result.evidenceFocusDisabled)throw new Error('Unsupported 3D evidence state')
  await page.getByRole('button',{name:'Photo 01',exact:true}).click()
  await page.locator('.scene-comparison img').waitFor()
  result.photo=await page.locator('.scene-comparison img').evaluate(img=>({complete:img.complete,width:img.naturalWidth,height:img.naturalHeight}))
  await page.getByRole('button',{name:'Walkthrough',exact:true}).click()
  await page.locator('canvas').dblclick({position:{x:360,y:220}})
  await page.waitForTimeout(600)
  const before=await page.locator('.scene-coordinate').textContent()
  await page.keyboard.down('KeyW');await page.waitForTimeout(650);await page.keyboard.up('KeyW')
  await page.keyboard.press('Escape');await page.waitForTimeout(300)
  const after=await page.locator('.scene-coordinate').textContent()
  result.movement={before,after,moved:before!==after}
  await page.getByRole('button',{name:'Playback / video',exact:true}).click()
  const downloadPromise=page.waitForEvent('download',{timeout:130000})
  await page.getByRole('button',{name:'Export as Video',exact:true}).click()
  result.duplicateExportPrevented=await page.getByRole('button',{name:'Export as Video',exact:true}).isDisabled()
  await page.waitForTimeout(5000)
  await page.locator('canvas').screenshot({path:path.join(output,'captured-caption.png')})
  const download=await downloadPromise,filename=download.suggestedFilename(),file=path.join(output,filename)
  await download.saveAs(file)
  result.video={filename,bytes:(await stat(file)).size,progress:await page.getByRole('progressbar',{name:'Tour progress'}).getAttribute('value')}
  const base64=(await readFile(file)).toString('base64')
  result.video.decoded=await page.evaluate(async data=>{
    const url=URL.createObjectURL(new Blob([Uint8Array.from(atob(data),c=>c.charCodeAt(0))],{type:'video/webm'}))
    const video=document.createElement('video');video.muted=true;video.src=url
    await new Promise((resolve,reject)=>{video.onloadeddata=resolve;video.onerror=reject;setTimeout(()=>reject(new Error('Decode timeout')),10000)})
    await video.play();const info={width:video.videoWidth,height:video.videoHeight,readyState:video.readyState}
    video.pause();URL.revokeObjectURL(url);return info
  },base64)
  result.recordingFinished=await page.getByRole('button',{name:'Export as Video',exact:true}).isEnabled()
  if(result.authoredGeometryRequested||result.errors.length)throw new Error('Unexpected reference geometry or browser error')
}catch(error){result.failure=error.message;process.exitCode=1;await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}).catch(()=>{})}
finally{
  await writeFile(path.join(output,'results.json'),JSON.stringify(result,null,2))
  console.log(JSON.stringify(result,null,2));await browser.close()
}
