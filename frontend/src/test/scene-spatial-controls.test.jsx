import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, it, vi } from 'vitest'
import { SceneExplorer } from '../features/scene/SceneExplorer'
import { confidenceBand, confidenceColor, measurementEndpoint } from '../features/scene/sceneMath'

vi.mock('../features/scene/SceneCanvas',()=>({SceneCanvas:()=> <div>Renderer</div>}))
vi.mock('../features/scene/ScenePhoto',()=>({ScenePhoto:()=> <div>Source photo</div>}))

it('keeps unknown confidence distinct from low support',()=>{
  expect(confidenceBand(null)).toBe('UNKNOWN')
  expect(confidenceBand(NaN)).toBe('UNKNOWN')
  expect(confidenceBand(1.1)).toBe('UNKNOWN')
  expect(confidenceBand(.7)).toBe('HIGH')
  expect(confidenceBand(.4)).toBe('MEDIUM')
  expect(confidenceBand(.39)).toBe('LOW')
  expect(confidenceColor(.39)).not.toBe(confidenceColor(.7))
})

it('projects height only when the vertical axis is aligned',()=>{
  expect(measurementEndpoint([1,2,3],[4,6,8],'height','Y')).toEqual([1,6,3])
  expect(measurementEndpoint([1,2,3],[4,6,8],'height',null)).toBeNull()
  expect(measurementEndpoint([1,2,3],[4,6,8],'distance',null)).toEqual([4,6,8])
  expect(measurementEndpoint(null,[4,6,8],'height','Y')).toBeNull()
})

it('exposes measurement controls and honest estimated evidence metadata',()=>{
  const scene={case_id:'test',title:'Test',provenance:'photographic_reconstruction',geometry:{preview:[]},cameras:[],images:[],quality:{},warnings:[],
    evidence:[{id:'a',label:'E-001',class:'Knife',category:'Weapons',position:[1,2,3],coordinate_source:'dense_ray_estimate',coordinate_confidence:.3,confidence:.6,status:'ESTIMATED',uncertainty_metres:.05,bbox:[1,2,3,4]}]}
  render(<MemoryRouter><SceneExplorer scene={scene}/></MemoryRouter>)
  const cameraControls=screen.getByRole('combobox',{name:'Camera controls'})
  expect(cameraControls).toHaveValue('free')
  fireEvent.change(cameraControls,{target:{value:'third'}})
  expect(cameraControls).toHaveValue('third')
  fireEvent.change(cameraControls,{target:{value:'first'}})
  expect(cameraControls).toHaveValue('first')
  expect(screen.getByRole('option',{name:'Height (aligned Y axis)'})).toBeDisabled()
  fireEvent.click(screen.getByRole('button',{name:/E-001/}))
  expect(screen.getByText('LOW',{selector:'dd'})).toBeInTheDocument()
  expect(screen.getByText(/0.0500 m — heuristic/)).toBeInTheDocument()
  expect(screen.getByText('1 / 2 / 3 / 4')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button',{name:'Measure from evidence'}))
  expect(screen.getByRole('button',{name:'Choose second point'})).toBeInTheDocument()
})
