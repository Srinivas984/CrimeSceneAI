// Read-only real recovered-mesh collision probe. Only the browser's camera
// manifest is replaced; the probe is NOT a registered historical viewpoint.
import { chromium } from '../.runtime/browser/node_modules/playwright-core/index.mjs'
import { Matrix4, Vector3 } from '../frontend/node_modules/three/build/three.module.js'
import { PLYLoader } from '../frontend/node_modules/three/examples/jsm/loaders/PLYLoader.js'
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'

if(!process.env.SCENE_VALIDATION_TOKEN)throw new Error('Ephemeral local session required')
const output=path.resolve('demo/validation',`collision-${Date.now()}`)
await mkdir(output,{recursive:true})
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
const context=await browser.newContext({viewport:{width:1600,height:1100}})
const headers={Authorization:`Bearer ${process.env.SCENE_VALIDATION_TOKEN}`}
const result={output,scope:'Existing recovered mesh; artificial camera probe, not an observed camera or a room-completeness test',errors:[]}
const page=await context.newPage()
page.setDefaultTimeout(20000)
page.on('pageerror',error=>result.errors.push(error.message))
try{
  const response=await context.request.get('http://127.0.0.1:8000/api/demo/calibrated/scene',{headers})
  if(!response.ok())throw new Error(`Manifest HTTP ${response.status()}`)
  const scene=await response.json()
  if(!scene.geometry.mesh_url||!scene.geometry.transform)throw new Error('Aligned recovered mesh required')
  const mesh=await context.request.get(`http://127.0.0.1:8000${scene.geometry.mesh_url}`,{headers})
  if(!mesh.ok())throw new Error(`Mesh HTTP ${mesh.status()}`)
  const bytes=await mesh.body(), geometry=new PLYLoader().parse(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength))
  const {rotation:r,translation:t,scale:s}=scene.geometry.transform
  geometry.applyMatrix4(new Matrix4().set(s*r[0][0],s*r[0][1],s*r[0][2],t[0],s*r[1][0],s*r[1][1],s*r[1][2],t[1],s*r[2][0],s*r[2][1],s*r[2][2],t[2],0,0,0,1))
  const positions=geometry.getAttribute('position'),indices=geometry.index
  if(!indices)throw new Error('Mesh has no recovered triangles')
  let chosen=null
  for(let i=0;i<indices.count;i+=3){
    const a=new Vector3().fromBufferAttribute(positions,indices.getX(i)),b=new Vector3().fromBufferAttribute(positions,indices.getX(i+1)),c=new Vector3().fromBufferAttribute(positions,indices.getX(i+2))
    const cross=b.clone().sub(a).cross(c.clone().sub(a)),area=cross.length()/2,normal=cross.normalize()
    if(Math.abs(normal.y)<.2&&(!chosen||area>chosen.area))chosen={triangle:i/3,area,normal,center:a.add(b).add(c).divideScalar(3)}
  }
  if(!chosen)throw new Error('No suitable near-vertical recovered triangle')
  const direction=new Vector3(chosen.normal.x,0,chosen.normal.z).normalize()
  const start=chosen.center.clone().addScaledVector(direction,.5)
  result.probe={triangle:chosen.triangle,area:chosen.area,center:chosen.center.toArray(),start:start.toArray()}
  const probe={...scene,title:'Recovered surface collision probe — artificial test viewpoint',experimental:false,
    geometry:{...scene.geometry,point_cloud_url:null},evidence:[],images:[],
    cameras:[{id:'probe',name:'Artificial collision test viewpoint',position:start.toArray(),forward:direction.negate().toArray(),up:[0,1,0]}]}
  await context.addInitScript(token=>localStorage.setItem('forensic_access_token',token),process.env.SCENE_VALIDATION_TOKEN)
  await page.route('**/api/demo/calibrated/scene?*',route=>route.fulfill({json:probe}))
  await page.goto('http://127.0.0.1:5173/cases/synthetic-calibrated/scene')
  await page.getByText(/Estimated surface.*rendered vertices/).waitFor({timeout:60000})
  await page.getByRole('button',{name:'Walkthrough',exact:true}).click()
  await page.getByLabel('Camera controls').selectOption('first')
  await page.locator('canvas').dblclick()
  if(!await page.evaluate(()=>Boolean(document.pointerLockElement)))throw new Error('Mouse lock unavailable')
  const position=async()=>new Vector3(...(await page.locator('.scene-coordinate').textContent()).split('Camera: ')[1].split(' · ')[0].split(' / ').map(Number))
  await page.waitForTimeout(350)
  const before=await position()
  await page.keyboard.down('KeyW');await page.waitForTimeout(1600)
  const atWall=await position()
  await page.waitForTimeout(800);await page.keyboard.up('KeyW');await page.waitForTimeout(350)
  const after=await position()
  await page.keyboard.press('Escape')
  result.movement={before:before.toArray(),atWall:atWall.toArray(),after:after.toArray(),travel:before.distanceTo(after),stoppedDelta:atWall.distanceTo(after)}
  await page.getByLabel('Environment',{exact:true}).uncheck()
  await page.locator('canvas').dblclick()
  await page.keyboard.down('KeyW');await page.waitForTimeout(700);await page.keyboard.up('KeyW');await page.waitForTimeout(350)
  result.hiddenLayerDelta=after.distanceTo(await position())
  await page.keyboard.press('Escape')
  result.passed=result.movement.travel>.05&&result.movement.travel<.5&&result.movement.stoppedDelta<.02&&result.hiddenLayerDelta<.02&&!result.errors.length
  await page.screenshot({path:path.join(output,'collision.png'),fullPage:true})
  if(!result.passed)throw new Error('Recovered surface did not stop probe as expected')
  geometry.dispose()
}catch(error){result.failure=error.message;process.exitCode=1}
finally{await writeFile(path.join(output,'results.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));await browser.close()}
