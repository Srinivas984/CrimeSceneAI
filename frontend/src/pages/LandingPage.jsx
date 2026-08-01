import { motion } from 'framer-motion'
import { Button } from '../components/common/Button'
import { Panel } from '../components/common/Panel'
import { SectionHeader } from '../components/common/SectionHeader'
import { StatusBadge } from '../components/common/StatusBadge'
import { ROUTES } from '../constants/routes'

const capabilities = [
  ['01', '3D reconstruction', 'Resolve spatial geometry from overlapping scene imagery.'],
  ['02', 'Object detection', 'Locate and classify evidence with traceable confidence scores.'],
  ['03', 'Event sequence inference', 'Read probable movement through spatial and temporal relationships.'],
  ['04', 'Evidence reporting', 'Export a formal, review-ready record of every finding.'],
]

const timeline = [
  ['01', '00:14:08', 'Entry via rear door', 'Access point detected'],
  ['02', '00:16:42', 'Struggle near table', 'Object displacement recorded'],
  ['03', '00:18:05', 'Object displaced', 'EX-01 position confirmed'],
  ['04', '00:21:17', 'Exit via window', 'Trajectory inferred'],
]

function ReconstructionDiagram() {
  return <Panel className="relative overflow-hidden p-7 md:p-8">
    <div className="flex items-center justify-between border-b border-line pb-5"><span className="technical-label text-ink">Reconstruction pipeline</span><span className="technical-label text-muted">Frame 0142 / 0038</span></div>
    <div className="relative mt-8 h-[310px] overflow-hidden blueprint-grid border border-line">
      <span className="technical-label absolute left-5 top-4 text-system">01 / Source capture</span>
      <div className="absolute left-[9%] top-[62px] h-[82px] w-[30%] border border-[#62819a]" />
      <div className="absolute right-[11%] top-[117px] h-10 w-16 border border-[#62819a]" />
      <div className="absolute left-[33%] top-[76px] h-px w-[45%] rotate-[-39deg] bg-system opacity-50" />
      <div className="absolute left-0 right-0 top-[48%] h-px bg-system scan-line" />
      <span className="technical-label absolute left-5 top-[57%] text-system">02 / Point cloud</span>
      <div className="absolute left-[13%] right-[10%] top-[64%] grid grid-cols-9 gap-5 opacity-80">{Array.from({ length: 45 }, (_, index) => <i key={index} className="h-1 w-1 rounded-full bg-[#6895bb]" />)}</div>
      <span className="technical-label absolute bottom-4 left-5 text-system">03 / Verified mesh</span>
      <div className="absolute bottom-[-30px] left-[21%] h-[115px] w-[50%] rotate-[12deg] border border-[#62819a]" />
      <span className="technical-label absolute bottom-10 right-[13%] border border-evidence px-2 py-1 text-evidence">EX-02</span>
    </div>
    <div className="mt-5 flex justify-between technical-label"><span className="text-muted">Geometry resolution 4.6 mm</span><StatusBadge tone="success">Verified</StatusBadge></div>
  </Panel>
}

export function LandingPage() {
  return <>
    <section id="overview" className="mx-auto grid min-h-[720px] max-w-[1600px] items-center gap-14 px-6 py-20 lg:grid-cols-[0.86fr_1fr] lg:px-10">
      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}>
        <p className="technical-label flex items-center gap-3 text-muted"><span className="h-2 w-2 border border-evidence" />Case reconstruction platform</p>
        <h1 className="mt-10 max-w-[650px] text-5xl font-semibold leading-[1.02] tracking-[-0.055em] text-ink sm:text-6xl lg:text-7xl">From photo evidence to a <span className="text-[#6d99c2]">verified scene.</span></h1>
        <p className="mt-8 max-w-[560px] text-lg leading-8 text-muted">SceneTrace converts documented scene imagery into an inspectable 3D reconstruction, with evidence markers and event sequences grounded in the source.</p>
        <div className="mt-10 flex flex-wrap gap-3"><Button to={ROUTES.workspaceHome}>Open case workspace <span aria-hidden>→</span></Button><Button to={ROUTES.workspaceHome} variant="secondary">View sample reconstruction <span aria-hidden>↘</span></Button></div>
        <p className="mt-16 border-t border-line pt-5 text-sm leading-6 text-muted"><span className="technical-label mr-5 text-evidence">01</span>Built for authorized investigative use<br /><span className="ml-8">by forensic teams and laboratories.</span></p>
      </motion.div>
      <motion.div initial={{ opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.5, delay: 0.1 }}><ReconstructionDiagram /></motion.div>
    </section>

    <section id="workspace" className="mx-auto max-w-[1760px] px-6 lg:px-10"><div className="grid border-y border-line md:grid-cols-2 xl:grid-cols-4">{capabilities.map(([number, title, description]) => <article key={number} className="min-h-[226px] border-line p-8 md:border-r xl:last:border-r-0"><div className="flex justify-between technical-label"><span className="text-muted">Module / {number}</span><span className="text-system">{number}</span></div><h3 className="mt-11 text-xl font-semibold text-ink">{title}</h3><p className="mt-3 max-w-[275px] leading-6 text-muted">{description}</p></article>)}</div></section>

    <section id="method" className="mx-auto grid max-w-[1600px] gap-16 px-6 py-28 lg:grid-cols-[0.8fr_1.2fr] lg:px-10"><SectionHeader eyebrow="Case timeline / inferred" title="A sequence grounded in the scene." description="Each transition is linked to a spatial observation, giving investigators a clear route from evidence to event." /><div className="relative grid gap-10 border-t border-line pt-8 sm:grid-cols-2">{timeline.map(([number, time, title, detail]) => <article key={number} className="relative"><span className="absolute -top-[49px] left-0 border border-system px-2 py-1 technical-label text-system">{number}</span><p className="technical-label text-evidence">{time}</p><h3 className="mt-5 text-lg font-semibold text-ink">{title}</h3><p className="mt-2 text-sm text-muted">{detail}</p></article>)}</div></section>

    <section className="border-t border-line"><div className="mx-auto flex max-w-[1600px] flex-col items-start justify-between gap-8 px-6 py-20 lg:flex-row lg:items-center lg:px-10"><SectionHeader eyebrow="Reporting / ready" title="Make every finding reviewable." description="Generate a formal report with case metadata, scene renders, evidence tables, and the inferred sequence." /><Button to={ROUTES.reports}>Generate report <span aria-hidden>▧</span></Button></div></section>
    <footer className="border-t border-line"><div className="mx-auto flex max-w-[1760px] flex-col gap-4 px-6 py-7 text-muted md:flex-row md:items-center md:justify-between lg:px-10"><div className="flex items-center gap-5"><span className="font-semibold text-ink">SceneTrace</span><span className="technical-label">Forensic Reconstruction Toolkit — Authorized investigative use</span></div><span className="technical-label">v0.8.14 / secure</span></div></footer>
  </>
}
