const widthClasses = {
  0: 'w-0',
  35: 'w-[35%]',
  42: 'w-[42%]',
  65: 'w-[65%]',
  68: 'w-[68%]',
  91: 'w-[91%]',
  100: 'w-full',
}

export function ProgressBar({ value }) {
  return <div className="h-1.5 w-full overflow-hidden bg-[#14181c]" role="progressbar" aria-valuenow={value} aria-valuemin="0" aria-valuemax="100"><div className={`h-full bg-system transition-[width] duration-300 ${widthClasses[value]}`} /></div>
}
