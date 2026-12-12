import Logo from './Logo.jsx'
import Spinner from './Spinner.jsx'

export default function FullPageLoader({ label = 'Loading…' }) {
  return (
    <div className="full-page-loader" role="status" aria-live="polite">
      <Logo size={44} showText={false} />
      <div className="full-page-loader__row">
        <Spinner size={18} />
        <span>{label}</span>
      </div>
    </div>
  )
}
