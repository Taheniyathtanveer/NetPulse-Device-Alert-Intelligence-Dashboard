import { FormEvent, useEffect, useState } from 'react'
import { api, type Device, type DeviceAnalytics, type DeviceType, type InventorySummary } from './api'

const deviceTypes: DeviceType[] = ['router', 'switch', 'server']

function formatTime(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [summary, setSummary] = useState<InventorySummary | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [form, setForm] = useState({ name: '', ip_address: '', device_type: 'router' as DeviceType })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [notice, setNotice] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [probingId, setProbingId] = useState<number | null>(null)

  async function refreshAll() {
    setError('')
    try {
      const [nextDevices, nextSummary, nextAnalytics] = await Promise.all([
        api.devices({ search, device_type: typeFilter, status: statusFilter }),
        api.summary(),
        api.analytics(),
      ])
      setDevices(nextDevices)
      setSummary(nextSummary)
      setAnalytics(nextAnalytics)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to load network data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => void refreshAll(), 180)
    return () => window.clearTimeout(timer)
  }, [search, typeFilter, statusFilter])

  async function addDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    setNotice('')
    setSubmitting(true)
    try {
      await api.register(form)
      setForm({ name: '', ip_address: '', device_type: 'router' })
      setNotice('Device registered and analytics refreshed.')
      await refreshAll()
    } catch (requestError) {
      setFormError(requestError instanceof Error ? requestError.message : 'Unable to register device')
    } finally {
      setSubmitting(false)
    }
  }

  async function runProbe(device: Device) {
    setProbingId(device.id)
    setNotice('')
    try {
      const result = await api.probe(device.id)
      setNotice(`${device.name}: ${result.message.toLowerCase()} (${result.status}).`)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Probe failed')
    } finally {
      setProbingId(null)
    }
  }

  const clearFilters = () => {
    setSearch('')
    setTypeFilter('')
    setStatusFilter('')
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="NetPulse overview">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span>NETPULSE</span>
        </a>
        <div className="topbar-right"><span className="live-dot" /> NETWORK OPERATIONS <span className="topbar-divider" /> CAPSTONE 07</div>
      </header>

      <section className="page-heading" id="overview">
        <div>
          <p className="eyebrow">CONTROL ROOM / INVENTORY</p>
          <h1>Network overview</h1>
          <p className="subheading">A clear read on device health and alert activity.</p>
        </div>
        <div className="snapshot"><span className="snapshot-label">DATA SOURCE</span><strong>SQLite · live API</strong></div>
      </section>

      {error && <div className="banner error-banner" role="alert"><span>{error}</span><button onClick={() => void refreshAll()}>Retry</button></div>}
      {notice && <div className="banner notice-banner" role="status">{notice}<button aria-label="Dismiss message" onClick={() => setNotice('')}>×</button></div>}

      <section className="summary-grid" aria-label="Inventory summary">
        <article className="summary-item summary-total"><span className="summary-label">TOTAL DEVICES</span><strong>{loading ? '—' : summary?.total_devices ?? 0}</strong><span className="summary-note">registered in inventory</span></article>
        <article className="summary-item"><span className="summary-label">ONLINE</span><strong className="metric-online">{loading ? '—' : summary?.online_devices ?? 0}</strong><span className="summary-note">responding devices</span></article>
        <article className="summary-item"><span className="summary-label">OFFLINE</span><strong className="metric-offline">{loading ? '—' : summary?.offline_devices ?? 0}</strong><span className="summary-note">requiring attention</span></article>
      </section>

      <section className="analytics-grid" aria-label="Network analytics">
        <article className="analytics-panel device-analytics">
          <div className="section-heading"><div><p className="eyebrow">DISTRIBUTION</p><h2>Device analytics</h2></div><span className="panel-index">01</span></div>
          {loading && <p className="state-copy">Loading device analytics…</p>}
          {!loading && analytics && analytics.total_devices === 0 && <p className="state-copy">No device data yet. Register a device to start the inventory.</p>}
          {!loading && analytics && analytics.total_devices > 0 && <div className="bar-list">
            {deviceTypes.map((type) => {
              const row = analytics.device_counts_by_type.find((item) => item.device_type === type) ?? { online: 0, offline: 0, device_type: type }
              const total = row.online + row.offline
              return <div className="bar-row" key={type}>
                <div className="bar-label"><span>{type}</span><strong>{total}</strong></div>
                <div className="stack-track" role="img" aria-label={`${type}: ${row.online} online, ${row.offline} offline`}>
                  {total > 0 && <><span className="stack-online" style={{ width: `${row.online / total * 100}%` }} /><span className="stack-offline" style={{ width: `${row.offline / total * 100}%` }} /></>}
                </div>
                <div className="bar-legend"><span><i className="legend-online" />{row.online} online</span><span><i className="legend-offline" />{row.offline} offline</span></div>
              </div>
            })}
          </div>}
        </article>

        <article className="analytics-panel alert-analytics">
          <div className="section-heading"><div><p className="eyebrow">EVENTS / ALL TIME</p><h2>Alert analytics</h2></div><span className="panel-index">02</span></div>
          {loading && <p className="state-copy">Loading alert analytics…</p>}
          {!loading && analytics && <>
            <div className="alert-metrics"><div><span>TOTAL ALERTS</span><strong>{analytics.total_alerts}</strong></div><div><span>REPEATED-ALERT DEVICES</span><strong>{analytics.repeated_alert_devices.length}</strong><small>devices with 2+ alerts</small></div></div>
            <div className="alert-columns">
              <div className="alert-column">
                <h3>Repeated-alert devices</h3>
                {analytics.repeated_alert_devices.length === 0 ? <p className="muted-empty">No devices have repeated alerts.</p> : <div className="repeat-table-wrap"><table className="repeat-table"><thead><tr><th>DEVICE</th><th>ALERTS</th></tr></thead><tbody>
                  {analytics.repeated_alert_devices.map((item) => <tr key={item.device_id}><td>{item.device_name}</td><td className="repeat-count">{item.alert_count}</td></tr>)}
                </tbody></table></div>}
              </div>
              <div className="alert-column latest-column">
                <h3>Latest alerts</h3>
                {analytics.latest_alerts.length === 0 ? <p className="muted-empty">No alerts recorded.</p> : <div className="latest-list">
                  {analytics.latest_alerts.slice(0, 3).map((alert) => <article className="latest-item" key={alert.id}><span className="alert-marker" /><div><strong>{alert.device_name}</strong><p>{alert.message}</p><time dateTime={alert.created_at}>{formatTime(alert.created_at)}</time></div></article>)}
                </div>}
              </div>
            </div>
            <p className="analytics-footnote">Alert totals cover all recorded history.</p>
          </>}
        </article>
      </section>

      <section className="work-area">
        <div className="inventory-area">
          <div className="section-heading inventory-heading"><div><p className="eyebrow">REGISTERED HARDWARE</p><h2>Device inventory</h2></div><span className="result-count">{loading ? '…' : `${devices.length} shown`}</span></div>
          <div className="filter-row">
            <label className="search-field"><span className="sr-only">Search devices</span><span aria-hidden="true">⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name or IP address" /></label>
            <label><span className="sr-only">Filter by type</span><select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}><option value="">All types</option>{deviceTypes.map((type) => <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>)}</select></label>
            <label><span className="sr-only">Filter by status</span><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}><option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
            <button className="text-button" onClick={clearFilters}>Clear filters</button>
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th><th>ADDED</th><th><span className="sr-only">Actions</span></th></tr></thead>
              <tbody>
                {loading && <tr><td className="table-state" colSpan={6}>Loading inventory…</td></tr>}
                {!loading && devices.map((device) => <tr key={device.id}>
                  <td className="device-name">{device.name}</td><td className="capitalize">{device.device_type}</td><td className="ip-cell">{device.ip_address}</td>
                  <td><span className={`status-pill status-${device.status}`}><i />{device.status}</span></td><td className="date-cell">{formatTime(device.created_at)}</td>
                  <td><button className="probe-button" title={`Run simulated probe for ${device.name}`} onClick={() => void runProbe(device)} disabled={probingId === device.id}>{probingId === device.id ? '…' : 'Probe'}</button></td>
                </tr>)}
                {!loading && devices.length === 0 && <tr><td className="table-state" colSpan={6}>{summary?.total_devices ? 'No devices match these filters.' : 'No devices registered yet.'}</td></tr>}
              </tbody>
            </table>
          </div>
        </div>

        <aside className="register-panel">
          <div className="section-heading"><div><p className="eyebrow">INVENTORY ACTION</p><h2>Add device</h2></div><span className="plus-mark" aria-hidden="true">+</span></div>
          <form onSubmit={addDevice}>
            <label>Device name<input required maxLength={120} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="e.g. Core router" /></label>
            <label>IP address<input required maxLength={45} value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="e.g. 10.0.0.1" /></label>
            <label>Device type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}>{deviceTypes.map((type) => <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>)}</select></label>
            {formError && <p className="form-error" role="alert">{formError}</p>}
            <button className="submit-button" type="submit" disabled={submitting}>{submitting ? 'Registering…' : 'Register device'}<span aria-hidden="true">↗</span></button>
          </form>
        </aside>
      </section>

      <footer><span>NETPULSE / CAPSTONE 07</span><span>Inventory and alert telemetry</span></footer>
    </main>
  )
}

export default App