import { render, screen, fireEvent } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { SceneHierarchy } from '../features/scene/SceneHierarchy'

it('links record selections without claiming segmented walls exist',()=>{
  const onSelect=vi.fn()
  render(<SceneHierarchy onSelect={onSelect} graph={{notice:'Record hierarchy only',
    nodes:[{id:'evidence',kind:'collection',label:'Evidence observations'},{id:'d',kind:'evidence',label:'E-001 Knife',evidence_id:'d1',status:'ESTIMATED',confidence:.6}],
    edges:[{source:'evidence',target:'d'}],gaps:[{kind:'wall',status:'UNKNOWN',confidence:0,reason:'Not segmented'}]}}/>)
  fireEvent.click(screen.getByText('Scene record hierarchy'))
  fireEvent.click(screen.getByRole('button',{name:/E-001 Knife/}))
  expect(onSelect).toHaveBeenCalledWith('d1')
  expect(screen.getByText(/wall: UNKNOWN/)).toBeInTheDocument()
})
