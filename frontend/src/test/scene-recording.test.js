import { describe,expect,it,vi } from 'vitest'
import { createSceneRecording } from '../features/scene/sceneRecording'

function setup(){
  const track={stop:vi.fn()},onComplete=vi.fn(),onError=vi.fn()
  class Recorder{
    static isTypeSupported=()=>true
    constructor(){Recorder.instance=this;this.state='inactive'}
    start(){this.state='recording'}
    stop(){this.state='inactive';this.ondataavailable({data:new Blob(['webm'])});this.onstop()}
  }
  return {track,onComplete,onError,Recorder,canvas:{captureStream:()=>({getTracks:()=>[track]})}}
}
describe('scene recording lifecycle',()=>{
  it('captures a nonempty artifact and stops tracks',()=>{
    const s=setup(),recording=createSceneRecording(s.canvas,s)
    recording.stop();recording.stop()
    expect(s.onComplete).toHaveBeenCalledTimes(1)
    expect(s.onComplete.mock.calls[0][0].size).toBeGreaterThan(0)
    expect(s.track.stop).toHaveBeenCalled()
  })
  it('cancel never downloads a partial artifact',()=>{
    const s=setup(),recording=createSceneRecording(s.canvas,s)
    recording.cancel()
    expect(s.onComplete).not.toHaveBeenCalled();expect(s.track.stop).toHaveBeenCalled()
  })
  it('handles recorder errors and releases tracks',()=>{
    const s=setup();createSceneRecording(s.canvas,s)
    s.Recorder.instance.onerror({error:new Error('encoder failed')})
    expect(s.onError).toHaveBeenCalledWith('encoder failed')
    expect(s.track.stop).toHaveBeenCalled()
  })
  it('rejects unsupported canvas capture',()=>{
    const s=setup();expect(()=>createSceneRecording({},s)).toThrow('capture')
  })
})
