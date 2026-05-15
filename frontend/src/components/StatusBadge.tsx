interface Props {
  status: string | boolean
}

export default function StatusBadge({ status }: Props) {
  const active = typeof status === 'boolean' ? status : status === 'mounted' || status === 'active'
  const color = active
    ? 'bg-green-100 text-green-800'
    : 'bg-yellow-100 text-yellow-800'
  const label = typeof status === 'boolean'
    ? (status ? 'Active' : 'Inactive')
    : status

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>
      {label}
    </span>
  )
}
