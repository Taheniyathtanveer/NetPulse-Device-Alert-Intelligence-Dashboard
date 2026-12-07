export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  id: number
  name: string
  ip_address: string
  device_type: DeviceType
  status: DeviceStatus
  created_at: string
}

export interface InventorySummary {
  total_devices: number
  online_devices: number
  offline_devices: number
}

export interface TypeStatusCount {
  device_type: DeviceType
  online: number
  offline: number
}

export interface DeviceStatusGroup {
  device_type: DeviceType
  status: DeviceStatus
  count: number
}

export interface AlertDeviceCount {
  device_id: number
  device_name: string
  alert_count: number
}

export interface LatestAlert {
  id: number
  device_id: number
  device_name: string
  message: string
  created_at: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  device_counts_by_type: TypeStatusCount[]
  device_counts_by_type_status: DeviceStatusGroup[]
  total_alerts: number
  alerts_per_device: AlertDeviceCount[]
  repeated_alert_devices: AlertDeviceCount[]
  latest_alerts: LatestAlert[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { detail?: string } | null
    throw new Error(body?.detail ?? `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

export const api = {
  devices: (params: { search?: string; device_type?: string; status?: string } = {}) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => value && query.set(key, value))
    return request<Device[]>(`/devices${query.size ? `?${query}` : ''}`)
  },
  summary: () => request<InventorySummary>('/summary'),
  analytics: () => request<DeviceAnalytics>('/analytics/devices'),
  register: (device: Pick<Device, 'name' | 'ip_address' | 'device_type'>) =>
    request<Device>('/devices', { method: 'POST', body: JSON.stringify(device) }),
  probe: (deviceId: number) => request<{ device_id: number; status: DeviceStatus; message: string }>(
    `/devices/${deviceId}/probe`, { method: 'POST' },
  ),
}