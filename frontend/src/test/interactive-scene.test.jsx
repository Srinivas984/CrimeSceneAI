import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { SceneExplorer } from '../features/scene/SceneExplorer'
import { cameraFieldOfView, filterEvidence, isRegistered, measurementBetween, selectObservationGroup } from '../features/scene/sceneMath'

vi.mock('../features/scene/SceneCanvas',()=>({SceneCanvas:({scene})=> <div data-testid="scene-canvas" data-mesh={scene.geometry.mesh_url??''}>3D canvas</div>}))
vi.mock('../features/scene/ScenePhoto',()=>({ScenePhoto:({image})=><div>Photo: {image?.file_name}</div>}))
const registered={id:'a',label:'E001',class:'Hammer',category:'Weapons',confidence:.9,coordinate_confidence:.8,coordinate_source:'reconstructed_3d',position:[0,0,0],image_id:'photo-a',bbox:[1,2,30,40],status:'ESTIMATED'}
const fallback={...registered,id:'b',label:'E002',position:null,coordinate_source:'image_plane_fallback',registration_support:1,source_case_id:'original-case'}
const scene={case_id:'test',title:'Test scene',provenance:'photographic_reconstruction',units:'reconstruction units',geometry:{preview:[]},evidence:[registered,fallback],cameras:[],images:[{id:'photo-a',file_name:'original.png'}],quality:{},warnings:['Uncalibrated scale']}

it('does not present authored reference objects as measured detections',()=>{
  const reference={...scene,provenance:'synthetic_ground_truth',evidence:[{...registered,
    id:'truth-hammer',label:'T001',confidence:null,coordinate_source:'synthetic_ground_truth',image_id:null,bbox:null}]}
  render(<MemoryRouter><SceneExplorer scene={reference}/></MemoryRouter>)
  fireEvent.click(screen.getByRole('button',{name:/T001/}))
  expect(screen.getByText('Authored reference objects')).toBeInTheDocument()
  expect(screen.getByText('Authored coordinates; not measured reconstruction confidence')).toBeInTheDocument()
  expect(screen.getByRole('button',{name:'View detection'})).toBeDisabled()
  expect(screen.getByRole('button',{name:'View original evidence'})).toBeDisabled()
})

it('keeps camera markers hidden initially but available through the layer toggle',()=>{
  render(<MemoryRouter><SceneExplorer scene={scene}/></MemoryRouter>)
  const toggle=screen.getByRole('checkbox',{name:'Cameras'})
  expect(toggle).not.toBeChecked()
  fireEvent.click(toggle)
  expect(toggle).toBeChecked()
})

it('defaults experimental views to observed points and allows explicit surface selection',async()=>{
  render(<MemoryRouter><SceneExplorer scene={{...scene,experimental:true,geometry:{point_cloud_url:'/api/cloud',mesh_url:'/api/mesh',preview:[]}}}/></MemoryRouter>)
  expect(await screen.findByTestId('scene-canvas')).toHaveAttribute('data-mesh','')
  expect(screen.getByRole('button',{name:'Recovered point cloud'})).toHaveAttribute('aria-pressed','true')
  fireEvent.click(screen.getByRole('button',{name:'Estimated surface'}))
  expect(screen.getByTestId('scene-canvas')).toHaveAttribute('data-mesh','/api/mesh')
})

describe('scene geometry and uncertainty',()=>{
  it('measures distances without inventing metres',()=>{
    expect(measurementBetween([0,0,0],[3,4,0])).toEqual({value:5,unit:'reconstruction units',calibrated:false})
    expect(measurementBetween([0,0,0],[3,4,0],.1).value).toBe(.5)
    expect(measurementBetween(null,[0,0,0])).toBeNull()
  })
  it('never positions fallback or nonfinite observations',()=>{
    expect(isRegistered(fallback)).toBe(false)
    expect(isRegistered({...registered,position:[NaN,1,2]})).toBe(false)
    expect(filterEvidence([registered,fallback],{})).toEqual([registered])
    expect(filterEvidence([registered],{Weapons:false})).toEqual([])
  })
  it('groups only shared nonnull identities, not same class',()=>{
    expect(selectObservationGroup([registered,fallback],registered)).toEqual([registered])
    expect(selectObservationGroup([{...registered,entity_id:'x'},{...fallback,entity_id:'x'}],{entity_id:'x'})).toHaveLength(2)
  })
  it('uses focal length and sensor height for camera field of view',()=>{
    expect(cameraFieldOfView({model_id:1,height:1000,parameters:[500,500,500,500]})).toBeCloseTo(90)
  })
})

it('preserves selection across modes, traceability and unknown status',async()=>{
  render(<MemoryRouter><SceneExplorer scene={scene}/></MemoryRouter>)
  fireEvent.click(screen.getByRole('button',{name:/E001/}))
  expect(screen.getByText('3D registered · estimated',{selector:'dd'})).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button',{name:'View original evidence'}))
  expect(screen.getByText('Photo: original.png')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button',{name:'Scene map'}))
  expect(screen.getByRole('button',{name:'Scene map'})).toHaveAttribute('aria-pressed','true')
  fireEvent.click(screen.getByRole('button',{name:/E002/}))
  expect(screen.getByText('Image-plane fallback',{selector:'dd'})).toBeInTheDocument()
  expect(screen.getByText('1 reconstructed feature observation(s)')).toBeInTheDocument()
  expect(screen.getByText('original-case')).toBeInTheDocument()
  expect(screen.getByRole('button',{name:'Focus evidence'})).toBeDisabled()
  fireEvent.click(screen.getByRole('button',{name:'Measure two points'}))
  expect(screen.getByRole('button',{name:'Choose first point'})).toBeInTheDocument()
})
