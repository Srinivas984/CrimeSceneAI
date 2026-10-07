// Local integration verification. Token is supplied in memory by the caller and never logged.
import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { mkdir, readFile, writeFile, stat } from 'node:fs/promises'
import path from 'node:path'

const output=path.resolve(process.env.SCENE_VALIDATION_OUTPUT||'demo/generated/validation')
await mkdir(output,{recursive:true})
if(!process.env.SCENE_VALIDATION_TOKEN)throw new Error('Provide an ephemeral local SCENE_VALIDATION_TOKEN')
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
const context=await browser.newContext({viewport:{width:1600,height:1050},acceptDownloads:true})
await context.addInitScript(token=>localStorage.setItem('forensic_access_token',token),process.env.SCENE_VALIDATION_TOKEN)
const page=await context.newPage(),errors=[]
page.on('pageerror',e=>errors.push(e.message))
const result={errors}
try{
  await page.goto('http://127.0.0.1:5173/cases/synthetic-lab/scene')
  await page.getByText('Synthetic ground-truth geometry loaded',{exact:true}).waitFor({timeout:60000})
  await page.locator('canvas').waitFor()
  await page.screenshot({path:path.join(output,'reference-scene.png'),fullPage:true})
  result.sceneLoaded=true
  await page.getByRole('button',{name:/T001/}).click()
  await page.getByRole('button',{name:'View original evidence'}).click()
  await page.locator('.scene-comparison img').waitFor({timeout:15000})
  result.sourcePhoto=await page.locator('.scene-comparison img').evaluate(img=>({loaded:img.complete,width:img.naturalWidth,height:img.naturalHeight}))
  await page.getByRole('button',{name:'Scene map',exact:true}).click()
  result.mapSelection=await page.getByRole('button',{name:/T001/}).getAttribute('aria-pressed')==='true'
  await page.screenshot({path:path.join(output,'map-and-source.png'),fullPage:true})
  await page.getByRole('button',{name:'Walkthrough',exact:true}).click()
  await page.locator('canvas').dblclick({position:{x:360,y:220}})
  await page.waitForTimeout(600) // Wait for the mode transition before measuring WASD movement.
  const before=await page.locator('.scene-coordinate').textContent()
  await page.keyboard.down('KeyW');await page.waitForTimeout(700);await page.keyboard.up('KeyW');await page.keyboard.press('Escape');await page.waitForTimeout(300)
  const after=await page.locator('.scene-coordinate').textContent()
  result.movement={before,after,moved:before!==after}
  await page.getByRole('button',{name:'Playback / video'}).click()
  await page.getByRole('button',{name:'Export as Video'}).waitFor()
  const supported=await page.getByRole('button',{name:'Export as Video'}).isEnabled()
  result.recordingSupported=supported
  if(supported){
    const downloadPromise=page.waitForEvent('download',{timeout:100000})
    await page.getByRole('button',{name:'Export as Video'}).click()
    result.duplicateExportPrevented=await page.getByRole('button',{name:'Export as Video'}).isDisabled()
    await page.waitForTimeout(5000)
    await page.locator('canvas').screenshot({path:path.join(output,'recorded-caption-canvas.png')})
    const download=await downloadPromise
    const filename=download.suggestedFilename(), file=path.join(output,filename)
    await download.saveAs(file)
    result.video={filename,bytes:(await stat(file)).size,completion:await page.getByRole('progressbar',{name:'Tour progress'}).getAttribute('value')}
    const encoded=(await readFile(file)).toString('base64')
    result.video.playback=await page.evaluate(async base64=>{
      const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0))
      const url=URL.createObjectURL(new Blob([bytes],{type:'video/webm'})),video=document.createElement('video')
      video.src=url;video.muted=true
      await new Promise((resolve,reject)=>{video.onloadeddata=resolve;video.onerror=()=>reject(new Error('WebM decode failed'));setTimeout(()=>reject(new Error('WebM decode timeout')),10000)})
      await video.play()
      const details={width:video.videoWidth,height:video.videoHeight,readyState:video.readyState}
      video.pause();URL.revokeObjectURL(url);return details
    },encoded)
    result.nonRecording=await page.getByRole('button',{name:'Export as Video'}).isEnabled()
  }
  await page.getByRole('link',{name:/Open recovered case/}).click()
  await page.getByText(/Point cloud.*rendered vertices/).waitFor({timeout:60000})
  result.recoveredGeometry=await page.getByText(/Point cloud.*rendered vertices/).textContent()
  await page.screenshot({path:path.join(output,'recovered-scene.png'),fullPage:true})
  await writeFile(path.join(output,'browser-results.json'),JSON.stringify(result,null,2))
  console.log(JSON.stringify(result,null,2))
}catch(error){
  result.failure=error.message
  await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}).catch(()=>{})
  await writeFile(path.join(output,'browser-results.json'),JSON.stringify(result,null,2))
  console.error(JSON.stringify(result,null,2));process.exitCode=1
}finally{await browser.close()}
