import { useEffect, useState, type ReactNode } from 'react'
import { Activity, Network, Router, Server, WifiOff } from 'lucide-react'

type Device = {
  id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadDevices() {
    setLoading(true)
    setError('')
    try {
      const response = await fetch('/api/devices')
      if (!response.ok) throw new Error(`Could not load devices (${response.status})`)
      setDevices(await response.json() as Device[])
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not load devices')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void loadDevices() }, [])

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.length - online

  return (
    <main className="demo-page">
      <header className="demo-header">
        <a className="demo-brand" href="#"><span><Activity size={21} /></span>NetPulse</a>
        <span className="demo-tag">DEMO 05 · LIVE INVENTORY</span>
      </header>
      <section className="demo-intro">
        <div className="demo-kicker">NETWORK OPERATIONS</div>
        <div className="demo-title-row"><div><h1>Device dashboard</h1><p>Your network inventory, connected to the live FastAPI service.</p></div><button className="demo-button" onClick={() => void loadDevices()} disabled={loading}><Activity size={15} /> Refresh</button></div>
      </section>
      {error && <div className="demo-error" role="alert">{error}<button onClick={() => void loadDevices()}>Try again</button></div>}
      <section className="demo-stats" aria-label="Device summary">
        <Stat icon={<Network size={18} />} label="Total devices" value={devices.length} color="purple" />
        <Stat icon={<Activity size={18} />} label="Online" value={online} color="green" />
        <Stat icon={<WifiOff size={18} />} label="Offline" value={offline} color="amber" />
      </section>
      <section className="demo-table-card">
        <div className="demo-table-heading"><div><h2>Device inventory</h2><p>All registered network devices</p></div><span className="demo-live"><i /> Live API</span></div>
        <div className="demo-scroll"><table><thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th><th>ID</th></tr></thead><tbody>
          {loading ? <tr><td className="demo-empty" colSpan={5}>Loading inventory…</td></tr>
            : devices.length ? devices.map((device) => <DeviceRow key={device.id} device={device} />)
              : error ? <tr><td className="demo-empty" colSpan={5}>Inventory is unavailable. Try again when the API is running.</td></tr>
                : <tr><td className="demo-empty" colSpan={5}>No devices found. Run the device seed script to load the demo inventory.</td></tr>}
        </tbody></table></div>
        <div className="demo-table-footer">Showing {devices.length} devices <span>Refresh to load the latest from SQLite</span></div>
      </section>
      <footer className="demo-footer">Hands-on 05 <span>FastAPI · SQLite · React</span></footer>
    </main>
  )
}

function Stat({ icon, label, value, color }: { icon: ReactNode; label: string; value: number; color: string }) {
  return <article className="demo-stat"><span className={`demo-stat-icon ${color}`}>{icon}</span><div><span>{label}</span><strong>{value}</strong></div></article>
}

function DeviceRow({ device }: { device: Device }) {
  const Icon = device.device_type === 'router' ? Router : device.device_type === 'switch' ? Network : Server
  return <tr><td><span className="demo-device"><i><Icon size={15} /></i><strong>{device.name}</strong></span></td><td><span className="demo-type">{device.device_type}</span></td><td><code>{device.ip_address}</code></td><td><span className={`demo-status ${device.status}`}><i />{device.status}</span></td><td><code title={device.id}>{device.id.length > 14 ? `${device.id.slice(0, 8)}…${device.id.slice(-4)}` : device.id}</code></td></tr>
}

export default App
