import { expect, it, vi } from 'vitest'
import { BoxGeometry, DoubleSide, Group, Mesh, MeshBasicMaterial, Points, Raycaster, Vector3 } from 'three'
import { surfaceBlocksMovement } from '../features/scene/sceneNavigation'

it('blocks a step crossing a recovered triangle surface, including a hidden layer',()=>{
  const root=new Group(),geometry=new BoxGeometry(.1,2,2),material=new MeshBasicMaterial({side:DoubleSide})
  const wall=new Mesh(geometry,material);wall.position.x=1;root.add(wall)
  const ray=new Raycaster(),origin=new Vector3(),direction=new Vector3(1,0,0)
  expect(surfaceBlocksMovement(root,ray,origin,direction,.2,.05)).toBe(false)
  expect(surfaceBlocksMovement(root,ray,origin,direction,1,.05)).toBe(true)
  root.visible=false
  expect(surfaceBlocksMovement(root,ray,origin,direction,1,.05)).toBe(true)
  expect(surfaceBlocksMovement(root,ray,origin,new Vector3(-1,0,0),1,.05)).toBe(false)
  geometry.dispose();material.dispose()
})

it('does not raycast points or invent collision when surfaces are unavailable',()=>{
  const root=new Group(),cloud=new Points();cloud.raycast=vi.fn(()=>{throw new Error('Expensive point raycast')});root.add(cloud)
  expect(surfaceBlocksMovement(root,new Raycaster(),new Vector3(),new Vector3(1,0,0),1,.1)).toBe(false)
  expect(cloud.raycast).not.toHaveBeenCalled()
  expect(surfaceBlocksMovement(null,new Raycaster(),new Vector3(),new Vector3(1,0,0),1,.1)).toBe(false)
  cloud.geometry.dispose();cloud.material.dispose()
})
