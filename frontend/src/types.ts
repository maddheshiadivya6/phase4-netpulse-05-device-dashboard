export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export interface Device {
  id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
  created_at: string
}

export interface DeviceBreakdown {
  device_type: DeviceType
  status: DeviceStatus
  count: number
}

export interface DeviceAlertCount {
  device_id: string
  device_name: string
  alert_count: number
}

export interface LatestAlert {
  id: number
  device_id: string
  device_name: string
  message: string
  severity: string
  created_at: string
}

export interface Analytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  total_alerts: number
  repeated_alert_device_count: number
  device_breakdown: DeviceBreakdown[]
  device_alert_counts: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

export interface DeviceInput {
  name: string
  device_type: DeviceType
  ip_address: string
}
